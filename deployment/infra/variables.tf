variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "ap-south-1"
}

variable "vpc_id" {
  description = "Existing VPC ID"
  type        = string
  default     = "vpc-06a50bf08238b2546"
}

variable "public_subnet_id" {
  description = "Existing public subnet ID for the frontend EC2 instance"
  type        = string
  default     = "subnet-07408813ed5ea5fba"
}

variable "private_subnet_cidr" {
  description = "CIDR block for the new private subnet (backend EC2)"
  type        = string
  default     = "10.0.10.0/24"
}

variable "availability_zone" {
  description = "Availability zone for the private subnet"
  type        = string
  default     = "ap-south-1a"
}

variable "instance_type" {
  description = "EC2 instance type (free-tier eligible)"
  type        = string
  default     = "t3.micro"
}

variable "project_name" {
  description = "Prefix for naming AWS resources"
  type        = string
  default     = "shoply"
}

variable "key_name" {
  description = "Optional EC2 key pair name for SSH access"
  type        = string
  default     = "shoply-ec2-key"
}
