output "network_id" { value = aws_vpc.lab.id }
output "private_zone" { value = aws_route53_zone.lab.name }
output "empty_vault" { value = aws_s3_bucket.vault.id }
output "scope" { value = "LAB ONLY: synthetic probe at most; no production restore, no OT isolation" }

output "probe_enabled" { value = var.deploy_probe }
output "probe_instance_id" { value = var.deploy_probe ? aws_instance.probe[0].id : null }
output "collect_command" {
  description = "Read-only control-plane command used by scripts/lab.sh collect."
  value       = var.deploy_probe ? "aws ec2 get-console-output --latest --output text --region ${var.region} --instance-id ${aws_instance.probe[0].id}" : null
}
