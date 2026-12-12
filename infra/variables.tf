variable "location" {
  type    = string
  default = "denmarkeast"
}

variable "github_owner" {
  type        = string
  description = "Your GitHub username in lowercase (owner of the GHCR image)"
}

variable "app_sku" {
  type    = string
  default = "B1"
}