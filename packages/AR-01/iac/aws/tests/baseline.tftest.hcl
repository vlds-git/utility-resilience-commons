# Mock provider: no AWS API is called.
mock_provider "aws" {
  mock_data "aws_ssm_parameter" {
    defaults = {
      value = "ami-0123456789abcdef0"
    }
  }
}
variables {
  name         = "ar01lab"
  ack_lab_only = true
  storage_name = "ar01replaceunique"
  account_id   = "000000000000"
}
run "closed_foundation" {
  command = plan
  assert {
    condition     = !aws_subnet.recovery.map_public_ip_on_launch
    error_message = "No public address assignment"
  }
  assert {
    condition     = length(aws_default_security_group.closed.ingress) == 0 && length(aws_default_security_group.closed.egress) == 0
    error_message = "Default SG must be closed"
  }
  assert {
    condition     = length(aws_network_acl.closed.ingress) == 0 && length(aws_network_acl.closed.egress) == 0
    error_message = "ACL must be closed"
  }
  assert {
    condition     = aws_s3_bucket_public_access_block.vault.block_public_policy && aws_s3_bucket_public_access_block.vault.restrict_public_buckets
    error_message = "No public bucket policies"
  }
  assert {
    condition     = aws_s3_bucket_versioning.vault.versioning_configuration[0].status == "Enabled"
    error_message = "Versioning required"
  }
  assert {
    condition     = length(aws_instance.probe) == 0 && length(aws_vpc_endpoint.s3) == 0
    error_message = "Probe resources must not exist unless deploy_probe=true"
  }
  assert {
    condition     = aws_s3_bucket_lifecycle_configuration.vault.rule[0].noncurrent_version_expiration[0].noncurrent_days == 30
    error_message = "Noncurrent versions must expire"
  }
}
run "reject_unacknowledged_lab" {
  command = plan
  variables { ack_lab_only = false }
  expect_failures = [var.ack_lab_only]
}
run "reject_invalid_name" {
  command = plan
  variables { name = "bad name" }
  expect_failures = [var.name]
}
run "reject_invalid_ami" {
  command = plan
  variables { probe_ami_id = "not-an-ami" }
  expect_failures = [var.probe_ami_id]
}
run "probe_plan_is_private" {
  command = plan
  variables { deploy_probe = true }
  assert {
    condition     = aws_instance.probe[0].associate_public_ip_address == false && aws_instance.probe[0].private_ip == "10.77.10.10"
    error_message = "Probe must be private and own the published address"
  }
  assert {
    condition     = aws_instance.probe[0].metadata_options[0].http_tokens == "required"
    error_message = "IMDSv2 required"
  }
  assert {
    condition     = aws_vpc_endpoint.s3[0].vpc_endpoint_type == "Gateway"
    error_message = "S3 must be reached through a gateway endpoint"
  }
  assert {
    condition     = aws_vpc_security_group_egress_rule.probe_s3[0].from_port == 443 && aws_vpc_security_group_egress_rule.probe_s3[0].to_port == 443
    error_message = "Probe egress limited to HTTPS"
  }
  assert {
    condition     = alltrue([for r in aws_network_acl.closed.egress : r.action == "allow" && r.from_port == 443 && r.to_port == 443])
    error_message = "NACL egress limited to HTTPS"
  }
}
run "probe_apply_with_mocks" {
  command = apply
  variables { deploy_probe = true }
  assert {
    condition     = strcontains(aws_s3_bucket_policy.vault.policy, "aws:SourceVpce")
    error_message = "Bucket policy must confine object data to the lab endpoint"
  }
  assert {
    condition     = !strcontains(aws_iam_role_policy.probe[0].policy, "s3:Delete")
    error_message = "Probe role must not delete objects"
  }
  assert {
    condition     = output.collect_command != null
    error_message = "Collect command must be produced when the probe exists"
  }
}
run "reject_unbounded_version_history" {
  command = plan
  variables { noncurrent_version_days = 0 }
  expect_failures = [var.noncurrent_version_days]
}
