"""Github webhook handlers for CI app."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from gidgethub import routing
from gidgethub.sansio import Event
from safir.github.webhooks import GitHubPullRequestEventModel
from safir.slack.webhook import SlackRouteErrorHandler

from ..config import Config
from ..constants import GITHUB_WEBHOOK_WAIT_SECONDS
from ..dependencies.config import config_dependency
from ..dependencies.context import RequestContext, anonymous_context_dependency
from ..dependencies.github import ci_manager_dependency
from ..services.github_ci.ci_manager import CiManager

__all__ = ["api_router"]

api_router = APIRouter(route_class=SlackRouteErrorHandler)
"""Registers incoming HTTP GitHub webhook requests"""


gidgethub_router = routing.Router()
"""Registers handlers for specific GitHub webhook payloads"""


@api_router.post(
    "/webhook",
    summary="GitHub CI webhooks",
    description="Receives webhook events from the GitHub mobu CI app.",
    status_code=202,
)
async def post_webhook(
    context: Annotated[RequestContext, Depends(anonymous_context_dependency)],
    config: Annotated[Config, Depends(config_dependency)],
    ci_manager: Annotated[CiManager, Depends(ci_manager_dependency)],
) -> None:
    """Process GitHub webhook events for the mobu CI GitHubApp.

    Rejects webhooks from repositories that are not explicitly allowed via the
    mobu config and pull requests from other repositories. This should be
    exposed via a Gafaelfawr anonymous ingress.
    """
    if config.github_ci_app is None:
        raise RuntimeError("GitHub CI app configuration is missing")
    webhook_secret = config.github_ci_app.webhook_secret
    body = await context.request.body()
    event = Event.from_http(
        context.request.headers, body, secret=webhook_secret
    )

    repo = event.data.get("repository", {}).get("full_name")
    if repo not in config.github_ci_app.accepted_github_repos:
        context.logger.info(
            "Ignoring GitHub event for unaccepted repo",
            repo=repo,
            accepted_repos=config.github_ci_app.accepted_github_repos,
        )
        raise HTTPException(
            status_code=403,
            detail=(
                "Mobu is not configured to accept webhooks from this GitHub"
                " repository."
            ),
        )

    # Bind the X-GitHub-Delivery header to the logger context; this
    # identifies the webhook request in GitHub's API and UI for
    # diagnostics
    context.rebind_logger(github_app="ci", github_delivery=event.delivery_id)

    # Don't run for PRs from forks
    if event.event == "pull_request":
        head = event.data.get("pull_request", {}).get("head", {})

        # Some `pull_request` events may have a `null` repo value
        head_repo_id = (head.get("repo") or {}).get("id")
        base_repo_id = event.data.get("repository", {}).get("id")
        if head_repo_id != base_repo_id:
            context.logger.info(
                "Rejecting pull request from another repository",
                head_repo_id=head_repo_id,
                base_repo_id=base_repo_id,
            )
            raise HTTPException(
                status_code=403,
                detail=(
                    "Mobu CI only accepts pull requests from the base repo."
                ),
            )

    context.logger.info("Received GitHub webhook", payload=event.data)
    # Give GitHub some time to reach internal consistency.
    await asyncio.sleep(GITHUB_WEBHOOK_WAIT_SECONDS)
    await gidgethub_router.dispatch(
        event=event, context=context, ci_manager=ci_manager
    )


@gidgethub_router.register("pull_request", action="opened")
async def handle_pull_request_opened(
    event: Event, context: RequestContext, ci_manager: CiManager
) -> None:
    """Start a run when a PR is opened."""
    context.rebind_logger(
        github_webhook_event_type="pull_request",
        github_webhook_action="opened",
    )
    em = GitHubPullRequestEventModel.model_validate(event.data)

    # We never want to run notebooks from PRs from forks, so we intentionally
    # checkout the base repo and use a sha from the head. If the PR is from a
    # fork, then the git checkout will fail.
    # We explicitly check for this before we even dispatch this event, but this
    # is yet another safeguard.
    await ci_manager.enqueue(
        installation_id=em.installation.id,
        repo_name=em.repository.name,
        repo_owner=em.repository.owner.login,
        ref=em.pull_request.head.sha,
        pull_number=em.number,
    )

    context.logger.info("github ci webhook handled")


@gidgethub_router.register("pull_request", action="synchronize")
async def handle_pull_request_synchronize(
    event: Event, context: RequestContext, ci_manager: CiManager
) -> None:
    """Start a run for any change to the head branch of a PR."""
    context.rebind_logger(
        github_webhook_event_type="pull_request",
        github_webhook_action="synchronize",
    )
    em = GitHubPullRequestEventModel.model_validate(event.data)

    await ci_manager.enqueue(
        installation_id=em.installation.id,
        repo_name=em.repository.name,
        repo_owner=em.repository.owner.login,
        ref=em.pull_request.head.sha,
        pull_number=em.number,
    )

    context.logger.info("github ci webhook handled")
