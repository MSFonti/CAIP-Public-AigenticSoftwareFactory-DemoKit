# Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: github/terraform/org-baseline.tf
# Purpose: GitHub organisation baseline – settings, Actions policy, OIDC subject template, required custom properties
#          and two organisation rulesets (all default branches; stricter rules for crown-jewel repositories).
# Guidelines: G-L1-2, G-L6-1, G-L6-4, G-L8-1, G-IP2, G-L2-4
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Checked against the integrations/github 6.13.0 resource documentation on 2026-12-09. Attribute names of
# github_organization_settings and the repository_property block syntax are marked "verify" below.

# ---------- organisation settings (G-L8-1, G-IP2) – verify attribute names for the pinned version ----------
resource "github_organization_settings" "org" {
  billing_email                            = var.billing_email
  default_repository_permission            = "read"
  members_can_create_repositories          = false
  members_can_create_public_repositories   = false
  members_can_create_private_repositories  = false
  members_can_create_internal_repositories = false
  members_can_fork_private_repositories    = false
  web_commit_signoff_required              = true
}

# ---------- Actions policy (G-L6-4): only GitHub-owned, verified and listed actions ----------
resource "github_actions_organization_permissions" "actions" {
  enabled_repositories = "all"
  allowed_actions      = "selected"

  allowed_actions_config {
    github_owned_allowed = true
    verified_allowed     = true
    patterns_allowed     = var.allowed_action_patterns
  }
}

# ---------- OIDC subject template (G-L2-4): optional ID-based subject for the whole organisation ----------
# Default (false): GitHub's immutable subject repo:<owner>@<owner_id>/<repo>@<repo_id>:...
# Option (true):   repository_owner_id:<id>:repository_id:<id>:environment:<env> – set subjectFormat=id-template in
#                  infra/bicep/identities/gh-oidc-identity.bicep before switching.
resource "github_actions_organization_oidc_subject_claim_customization_template" "ids" {
  count              = var.use_id_based_subject_template ? 1 : 0
  include_claim_keys = ["repository_owner_id", "repository_id", "environment"]
}

# ---------- required custom properties (G-L1-2): gates and agents attach by property ----------
resource "github_organization_custom_properties" "classification" {
  property_name  = "classification"
  value_type     = "single_select"
  required       = true
  description    = "IP classification from the IP register (Part 1)."
  default_value  = "internal"
  allowed_values = ["public", "internal", "confidential", "crown-jewel"]
}

resource "github_organization_custom_properties" "criticality" {
  property_name  = "criticality"
  value_type     = "single_select"
  required       = true
  description    = "Business criticality of the service."
  default_value  = "medium"
  allowed_values = ["low", "medium", "high"]
}

resource "github_organization_custom_properties" "ai_level" {
  property_name  = "ai-level"
  value_type     = "single_select"
  required       = true
  description    = "Highest autonomy level an agent may use in this repository (A0 to A4)."
  default_value  = "A1"
  allowed_values = ["A0", "A1", "A2", "A3", "A4"]
}

resource "github_organization_custom_properties" "service_id" {
  property_name      = "service-id"
  value_type         = "string"
  required           = false
  description        = "Service ID that matches the sf-service-id tag in Azure."
  values_editable_by = "org_actors"
}

# ---------- ruleset for every default branch (G-L6-1) ----------
resource "github_organization_ruleset" "default_branch" {
  name        = "factory-baseline-default-branch"
  target      = "branch"
  enforcement = var.ruleset_enforcement # "evaluate" first, then "active"

  conditions {
    ref_name {
      include = ["~DEFAULT_BRANCH"]
      exclude = []
    }
    repository_name {
      include = ["~ALL"]
      exclude = []
    }
  }

  bypass_actors {
    actor_id    = var.platform_team_id
    actor_type  = "Team"
    bypass_mode = "pull_request"
  }

  rules {
    deletion            = true
    non_fast_forward    = true
    required_signatures = true

    pull_request {
      required_approving_review_count   = 1
      require_code_owner_review         = true
      dismiss_stale_reviews_on_push     = true
      require_last_push_approval        = true
      required_review_thread_resolution = true
      allowed_merge_methods             = ["squash"]
    }

    copilot_code_review {
      review_on_push             = true
      review_draft_pull_requests = false
    }

    required_status_checks {
      required_check {
        context = var.required_check_context
      }
      strict_required_status_checks_policy = true
    }

    required_code_scanning {
      required_code_scanning_tool {
        tool                      = "CodeQL"
        alerts_threshold          = "errors"
        security_alerts_threshold = "high_or_higher"
      }
    }
  }
}

# ---------- stricter ruleset for crown-jewel repositories (G-IP2, G-L6-1) ----------
# Targets repositories by custom property; verify the repository_property block syntax for 6.13.0.
resource "github_organization_ruleset" "crown_jewel" {
  name        = "factory-baseline-crown-jewel"
  target      = "branch"
  enforcement = var.ruleset_enforcement

  conditions {
    ref_name {
      include = ["~DEFAULT_BRANCH", "refs/heads/release/*"]
      exclude = []
    }
    repository_property {
      include {
        name            = "classification"
        property_values = ["crown-jewel"]
        source          = "custom"
      }
    }
  }

  rules {
    deletion            = true
    non_fast_forward    = true
    required_signatures = true

    pull_request {
      required_approving_review_count   = 2
      require_code_owner_review         = true
      dismiss_stale_reviews_on_push     = true
      require_last_push_approval        = true
      required_review_thread_resolution = true
      allowed_merge_methods             = ["squash"]

      required_reviewers {
        reviewer {
          id   = var.crown_jewel_reviewers_team_id
          type = "Team"
        }
        file_patterns     = ["**/*"]
        minimum_approvals = 1
      }
    }
  }

  depends_on = [github_organization_custom_properties.classification]
}
