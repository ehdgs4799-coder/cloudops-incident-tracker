locals {
  project              = "cloudops-iac"
  env                  = "dev"
  name_prefix          = "${local.project}-${local.env}"
  incidents_table_name = "${local.name_prefix}-incidents"
}
