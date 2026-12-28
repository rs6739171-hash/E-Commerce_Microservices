output "frontend_ecr_repository_url" {
  description = "ECR repository URL for frontend Docker image"
  value       = aws_ecr_repository.frontend.repository_url
}

output "backend_ecr_repository_url" {
  description = "ECR repository URL for backend Docker image"
  value       = aws_ecr_repository.backend.repository_url
}

output "private_subnet_id" {
  description = "Private subnet ID created for the backend EC2 instance"
  value       = aws_subnet.private.id
}

output "frontend_instance_id" {
  description = "Frontend EC2 instance ID (public subnet)"
  value       = aws_instance.frontend.id
}

output "frontend_public_ip" {
  description = "Elastic Public IP of the frontend EC2 instance"
  value       = aws_eip.frontend.public_ip
}

output "backend_instance_id" {
  description = "Backend EC2 instance ID (private subnet)"
  value       = aws_instance.backend.id
}

output "backend_private_ip" {
  description = "Private IP of the backend EC2 instance"
  value       = aws_instance.backend.private_ip
}
