# Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: github/terraform/main.tf
# Purpose: Terraform settings, pinned GitHub provider with GitHub App authentication, remote state in Azure via OIDC,
#          and the input variables of the GitHub organisation baseline.
# Guidelines: G-L1-1, G-L6-1, G-L2-4
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Authentication: the provider reads GITHUB_APP_ID, GITHUB_APP_INSTALLATION_ID and GITHUB_APP_PEM_FILE from the
# environment (see .github/workflows/drift-detection.yml). No personal access token is used.
# Init:  terraform -chdir=github/terraform init -backend-config="storage_account_name=<state-storage-account>" \
#          -backend-config="container_name=tfstate" -backend-config="key=github-daedalusforge.tfstate" \
#          -backend-config="resource_group_name=<state-resource-group>"
# Plan:  terraform -chdir=github/terraform plan -var-file=daedalusforge.tfvars

terraform {
  required_version = ">= 1.9.0"

  required_providers {
    github = {
      source  = "integrations/github"
      version = "= 6.13.0" # pinned exactly; read the release notes before every upgrade
    }
  }

  backend "azurerm" {
    use_oidc         = true # sign in to Azure with the workflow's OIDC token
    use_azuread_auth = true # no storage account keys
  }
}

provider "github" {
  owner = var.github_org
  app_auth {} # values come from GITHUB_APP_* environment variables
}

variable "github_org" {
  description = "GitHub organisation managed by this configuration."
  type        = string
  default     = "daedalusforge"
}

variable "billing_email" {
  description = "Billing contact of the organisation."
  type        = string
  default     = "<billing-email>"
}

variable "ruleset_enforcement" {
  description = "evaluate during the pilot, active after the MAJOR baseline release."
  type        = string
  default     = "evaluate"

  validation {
    condition     = contains(["disabled", "evaluate", "active"], var.ruleset_enforcement)
    error_message = "ruleset_enforcement must be disabled, evaluate or active."
  }
}

variable "platform_team_id" {
  description = "Numeric ID of the platform team that may bypass rulesets through pull requests only."
  type        = number
}

variable "crown_jewel_reviewers_team_id" {
  description = "Numeric ID of the team that must review changes in crown-jewel repositories."
  type        = number
}

variable "required_check_context" {
  description = "Status check produced by the central reusable CI workflow."
  type        = string
  default     = "factory-ci / build-test"
}

variable "allowed_action_patterns" {
  description = "Action patterns allowed besides GitHub-owned and verified actions."
  type        = list(string)
  default     = ["azure/*", "notaryproject/*", "hashicorp/setup-terraform@*", "docker/*", "daedalusforge/*"]
}

variable "use_id_based_subject_template" {
  description = "true = organisation-wide OIDC subject template with ID claims; false = GitHub default immutable subject."
  type        = bool
  default     = false
}

output "default_branch_ruleset_id" {
  value = github_organization_ruleset.default_branch.ruleset_id
}

output "crown_jewel_ruleset_id" {
  value = github_organization_ruleset.crown_jewel.ruleset_id
}
