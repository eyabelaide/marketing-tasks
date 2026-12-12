terraform {
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
    random  = { source = "hashicorp/random", version = "~> 3.6" }
  }
}

provider "azurerm" {
  features {}
  # the subscription id comes from the ARM_SUBSCRIPTION_ID environment variable
}

resource "random_string" "suffix" {
  length  = 5
  upper   = false
  special = false
}

resource "random_password" "db" {
  length  = 24
  special = false # avoids characters that break the connection URL
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-marketing-tasks"
  location = var.location
}

resource "azurerm_postgresql_flexible_server" "db" {
  name                          = "psql-mktasks-${random_string.suffix.result}"
  resource_group_name           = azurerm_resource_group.rg.name
  location                      = azurerm_resource_group.rg.location
  version                       = "16"
  administrator_login           = "tasksadmin"
  administrator_password        = random_password.db.result
  sku_name                      = "B_Standard_B1ms"
  storage_mb                    = 32768
  public_network_access_enabled = true

  lifecycle {
    ignore_changes = [zone]
  }
}

resource "azurerm_postgresql_flexible_server_database" "tasks" {
  name      = "tasksdb"
  server_id = azurerm_postgresql_flexible_server.db.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# Only Azure-hosted services can connect (not the open internet).
resource "azurerm_postgresql_flexible_server_firewall_rule" "azure_services" {
  name             = "AllowAzureServices"
  server_id        = azurerm_postgresql_flexible_server.db.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

resource "azurerm_service_plan" "plan" {
  name                = "asp-mktasks"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  os_type             = "Linux"
  sku_name            = var.app_sku
}

resource "azurerm_linux_web_app" "app" {
  name                = "app-mktasks-${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  service_plan_id     = azurerm_service_plan.plan.id
  https_only          = true

  site_config {
    always_on                         = true
    health_check_path                 = "/health"
    health_check_eviction_time_in_min = 5
    application_stack {
      docker_image_name   = "${var.github_owner}/marketing-tasks:latest"
      docker_registry_url = "https://ghcr.io"
    }
  }

  app_settings = {
    WEBSITES_PORT = "8000"
    DATABASE_URL  = "postgresql://tasksadmin:${random_password.db.result}@${azurerm_postgresql_flexible_server.db.fqdn}:5432/tasksdb?sslmode=require"
  }

  # The pipeline changes the image tag; don't let Terraform undo that.
  lifecycle {
    ignore_changes = [site_config[0].application_stack]
  }
}