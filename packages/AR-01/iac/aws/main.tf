locals {
  probe    = var.deploy_probe
  probe_ip = "10.77.10.10"
}

resource "aws_vpc" "lab" {
  cidr_block           = "10.77.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = { Name = var.name }
}
resource "aws_subnet" "recovery" {
  vpc_id                  = aws_vpc.lab.id
  cidr_block              = "10.77.10.0/24"
  map_public_ip_on_launch = false
  tags                    = { Name = "${var.name}-recovery" }
}
resource "aws_default_security_group" "closed" {
  vpc_id  = aws_vpc.lab.id
  ingress = []
  egress  = []
  tags    = { Name = "${var.name}-closed-default" }
}
# The VPC main route table stays adopted and empty (1.0.0). It is no longer
# associated with the subnet: a gateway endpoint adds a managed prefix-list
# route, and an inline "route = []" on the same table would fight that route.
resource "aws_default_route_table" "closed" {
  default_route_table_id = aws_vpc.lab.default_route_table_id
  route                  = []
  tags                   = { Name = "${var.name}-local-only" }
}
# 1.0.0: dedicated table without inline routes. Only the implicit
# local route and, with the probe, the S3 gateway endpoint route exist.
resource "aws_route_table" "recovery" {
  vpc_id = aws_vpc.lab.id
  tags   = { Name = "${var.name}-recovery-no-internet" }
}
resource "aws_route_table_association" "recovery" {
  subnet_id      = aws_subnet.recovery.id
  route_table_id = aws_route_table.recovery.id
}
# Stateless NACL. Closed without the probe. With the probe: HTTPS out and the
# corresponding return traffic. Routing has no internet target, so these rules
# only matter for the S3 gateway endpoint path.
resource "aws_network_acl" "closed" {
  vpc_id     = aws_vpc.lab.id
  subnet_ids = [aws_subnet.recovery.id]
  ingress = local.probe ? [{
    protocol        = "tcp"
    rule_no         = 100
    action          = "allow"
    cidr_block      = "0.0.0.0/0"
    ipv6_cidr_block = null
    from_port       = 1024
    to_port         = 65535
    icmp_type       = 0
    icmp_code       = 0
  }] : []
  egress = local.probe ? [{
    protocol        = "tcp"
    rule_no         = 100
    action          = "allow"
    cidr_block      = "0.0.0.0/0"
    ipv6_cidr_block = null
    from_port       = 443
    to_port         = 443
    icmp_type       = 0
    icmp_code       = 0
  }] : []
  tags = { Name = "${var.name}-deny-all" }
}
resource "aws_route53_zone" "lab" {
  name = "ar01.test"
  vpc { vpc_id = aws_vpc.lab.id }
}
# 1.0.0 placeholder kept. With deploy_probe=true the probe instance owns it.
resource "aws_route53_record" "placeholder" {
  zone_id = aws_route53_zone.lab.zone_id
  name    = "recovery.ar01.test"
  type    = "A"
  ttl     = 60
  records = [local.probe_ip]
}
resource "aws_s3_bucket" "vault" {
  bucket        = var.storage_name
  force_destroy = false
}
resource "aws_s3_bucket_public_access_block" "vault" {
  bucket                  = aws_s3_bucket.vault.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_ownership_controls" "vault" {
  bucket = aws_s3_bucket.vault.id
  rule { object_ownership = "BucketOwnerEnforced" }
}
resource "aws_s3_bucket_versioning" "vault" {
  bucket = aws_s3_bucket.vault.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "vault" {
  bucket = aws_s3_bucket.vault.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
# 1.0.0: versioning without lifecycle grows cost without bound.
resource "aws_s3_bucket_lifecycle_configuration" "vault" {
  bucket = aws_s3_bucket.vault.id
  rule {
    id     = "expire-noncurrent-versions"
    status = "Enabled"
    filter {}
    noncurrent_version_expiration {
      noncurrent_days = var.noncurrent_version_days
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}
resource "aws_s3_bucket_policy" "vault" {
  bucket = aws_s3_bucket.vault.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = concat(local.vault_base_statements, local.vault_probe_statements)
  })
  depends_on = [aws_s3_bucket_public_access_block.vault]
}
locals {
  vault_base_statements = [{
    Sid       = "DenyInsecureTransport"
    Effect    = "Deny"
    Principal = "*"
    Action    = "s3:*"
    Resource  = [aws_s3_bucket.vault.arn, "${aws_s3_bucket.vault.arn}/*"]
    Condition = { Bool = { "aws:SecureTransport" = "false" } }
  }]
  # 1.0.0: object reads/writes only through the lab gateway endpoint. Delete and
  # list stay possible for authorized IAM so that teardown remains feasible.
  vault_probe_statements = local.probe ? [{
    Sid       = "DenyObjectDataOutsideLabEndpoint"
    Effect    = "Deny"
    Principal = "*"
    Action    = ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"]
    Resource  = ["${aws_s3_bucket.vault.arn}/*"]
    Condition = { StringNotEquals = { "aws:SourceVpce" = aws_vpc_endpoint.s3[0].id } }
  }] : []
}

# ------------------------------------------------------------------ 1.0.0 probe
resource "aws_vpc_endpoint" "s3" {
  count             = local.probe ? 1 : 0
  vpc_id            = aws_vpc.lab.id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.recovery.id]
  # Endpoint policy: only this lab bucket is reachable through the endpoint.
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "OnlyLabBucket"
      Effect    = "Allow"
      Principal = "*"
      Action    = ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject", "s3:ListBucket", "s3:ListBucketVersions"]
      Resource  = [aws_s3_bucket.vault.arn, "${aws_s3_bucket.vault.arn}/*"]
    }]
  })
  tags = { Name = "${var.name}-s3-gateway" }
}
resource "aws_security_group" "probe" {
  count       = local.probe ? 1 : 0
  name        = "${var.name}-probe"
  description = "AR-01 probe: no ingress; HTTPS egress only to the S3 gateway prefix list"
  vpc_id      = aws_vpc.lab.id
  tags        = { Name = "${var.name}-probe" }
}
resource "aws_vpc_security_group_egress_rule" "probe_s3" {
  count             = local.probe ? 1 : 0
  security_group_id = aws_security_group.probe[0].id
  description       = "HTTPS to S3 through the gateway endpoint"
  prefix_list_id    = aws_vpc_endpoint.s3[0].prefix_list_id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}
resource "aws_iam_role" "probe" {
  count = local.probe ? 1 : 0
  name  = "${var.name}-probe"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}
resource "aws_iam_role_policy" "probe" {
  count = local.probe ? 1 : 0
  name  = "probe-prefix-only"
  role  = aws_iam_role.probe[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ProbePrefixObjects"
      Effect   = "Allow"
      Action   = ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"]
      Resource = ["${aws_s3_bucket.vault.arn}/probe/*"]
    }]
  })
}
resource "aws_iam_instance_profile" "probe" {
  count = local.probe ? 1 : 0
  name  = "${var.name}-probe"
  role  = aws_iam_role.probe[0].name
}
data "aws_ssm_parameter" "al2023" {
  count = local.probe && var.probe_ami_id == "" ? 1 : 0
  name  = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}
resource "aws_instance" "probe" {
  count                       = local.probe ? 1 : 0
  ami                         = var.probe_ami_id != "" ? var.probe_ami_id : data.aws_ssm_parameter.al2023[0].value
  instance_type               = var.probe_instance_type
  subnet_id                   = aws_subnet.recovery.id
  private_ip                  = local.probe_ip
  associate_public_ip_address = false
  vpc_security_group_ids      = [aws_security_group.probe[0].id]
  iam_instance_profile        = aws_iam_instance_profile.probe[0].name
  user_data_replace_on_change = true

  user_data = templatefile("${path.module}/../shared/probe/boot.sh.tftpl", {
    probe_gz_b64   = base64gzip(file("${path.module}/../shared/probe/probe.py"))
    cloud          = "aws"
    zone           = aws_route53_zone.lab.name
    expect_name    = aws_route53_record.placeholder.name
    expect_ip      = local.probe_ip
    bucket         = aws_s3_bucket.vault.bucket
    account        = ""
    container      = ""
    region         = var.region
    client_id      = ""
    egress_targets = "1.1.1.1:443,9.9.9.9:443"
  })

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    encrypted   = true
    volume_type = "gp3"
  }
  tags = { Name = "${var.name}-probe" }
}

# Optional basic monitoring: VPC flow logs to CloudWatch (billable).
resource "aws_cloudwatch_log_group" "flow" {
  count             = var.enable_flow_logs ? 1 : 0
  name              = "/ar01/${var.name}/vpc-flow"
  retention_in_days = 7
}
resource "aws_iam_role" "flow" {
  count = var.enable_flow_logs ? 1 : 0
  name  = "${var.name}-flow-logs"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "vpc-flow-logs.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}
resource "aws_iam_role_policy" "flow" {
  count = var.enable_flow_logs ? 1 : 0
  name  = "write-flow-log-group"
  role  = aws_iam_role.flow[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"]
      Resource = ["${aws_cloudwatch_log_group.flow[0].arn}:*"]
    }]
  })
}
resource "aws_flow_log" "lab" {
  count                = var.enable_flow_logs ? 1 : 0
  vpc_id               = aws_vpc.lab.id
  traffic_type         = "ALL"
  log_destination_type = "cloud-watch-logs"
  log_destination      = aws_cloudwatch_log_group.flow[0].arn
  iam_role_arn         = aws_iam_role.flow[0].arn
}
