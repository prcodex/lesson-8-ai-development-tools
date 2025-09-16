#!/usr/bin/env python3
"""
Lesson 8: SageMaker Studio Setup para Ferramentas AI
Configuração automática do SageMaker Studio para GitHub Copilot + Cursor + VSCode

Para iniciantes: Este script configura automaticamente o ambiente SageMaker Studio
"""

import os
import json
import time
import boto3
import argparse
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SageMakerStudioSetup:
    """
    Classe para configurar SageMaker Studio com ferramentas AI
    
    Para iniciantes: Esta classe automatiza toda a configuração do ambiente
    """
    
    def __init__(self, region: str = "us-east-1"):
        """
        Inicializa o setup do SageMaker Studio
        
        Args:
            region: Região AWS
        """
        self.region = region
        self.session = boto3.Session(region_name=region)
        
        # Clientes AWS
        self.sagemaker = self.session.client('sagemaker')
        self.iam = self.session.client('iam')
        self.ecr = self.session.client('ecr')
        self.sts = self.session.client('sts')
        
        # Configurações
        self.account_id = self.sts.get_caller_identity()['Account']
        self.domain_name = "lesson8-ai-development"
        self.role_name = "Lesson8-SageMaker-ExecutionRole"
        
        logger.info(f"🚀 SageMaker Studio Setup inicializado")
        logger.info(f"   Região: {region}")
        logger.info(f"   Account ID: {self.account_id}")
    
    def create_execution_role(self) -> str:
        """
        Cria role de execução para SageMaker
        
        Para iniciantes: Role é como uma "permissão" que permite ao SageMaker funcionar
        """
        logger.info("🔐 Criando role de execução para SageMaker...")
        
        # Trust policy para SageMaker
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {
                        "Service": "sagemaker.amazonaws.com"
                    },
                    "Action": "sts:AssumeRole"
                }
            ]
        }
        
        # Permissions policy
        permissions_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": [
                        "bedrock:InvokeModel",
                        "bedrock:InvokeModelWithResponseStream",
                        "bedrock:ListFoundationModels",
                        "bedrock:GetFoundationModel"
                    ],
                    "Resource": "*"
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "s3:GetObject",
                        "s3:PutObject",
                        "s3:DeleteObject",
                        "s3:ListBucket"
                    ],
                    "Resource": [
                        f"arn:aws:s3:::lesson8-ai-development-{self.account_id}",
                        f"arn:aws:s3:::lesson8-ai-development-{self.account_id}/*"
                    ]
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "ecr:GetAuthorizationToken",
                        "ecr:BatchCheckLayerAvailability",
                        "ecr:GetDownloadUrlForLayer",
                        "ecr:BatchGetImage"
                    ],
                    "Resource": "*"
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "logs:CreateLogGroup",
                        "logs:CreateLogStream",
                        "logs:PutLogEvents",
                        "logs:DescribeLogStreams"
                    ],
                    "Resource": "arn:aws:logs:*:*:*"
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "codecommit:GitPush",
                        "codecommit:GitPull",
                        "codecommit:ListRepositories"
                    ],
                    "Resource": "*"
                }
            ]
        }
        
        try:
            # Verificar se role já existe
            response = self.iam.get_role(RoleName=self.role_name)
            role_arn = response['Role']['Arn']
            logger.info(f"✅ Role já existe: {role_arn}")
            return role_arn
            
        except self.iam.exceptions.NoSuchEntityException:
            # Criar nova role
            response = self.iam.create_role(
                RoleName=self.role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description="Role para Lesson 8 - SageMaker com ferramentas AI"
            )
            role_arn = response['Role']['Arn']
            
            # Anexar policy
            self.iam.put_role_policy(
                RoleName=self.role_name,
                PolicyName="Lesson8-SageMaker-Policy",
                PolicyDocument=json.dumps(permissions_policy)
            )
            
            # Anexar managed policies
            managed_policies = [
                "arn:aws:iam::aws:policy/AmazonSageMakerFullAccess",
                "arn:aws:iam::aws:policy/AmazonBedrockFullAccess"
            ]
            
            for policy_arn in managed_policies:
                self.iam.attach_role_policy(
                    RoleName=self.role_name,
                    PolicyArn=policy_arn
                )
            
            logger.info(f"✅ Role criada: {role_arn}")
            return role_arn
    
    def create_s3_bucket(self) -> str:
        """
        Cria bucket S3 para dados do projeto
        
        Para iniciantes: S3 é o "armazenamento na nuvem" da AWS
        """
        logger.info("🪣 Criando bucket S3...")
        
        bucket_name = f"lesson8-ai-development-{self.account_id}"
        
        try:
            # Verificar se bucket já existe
            s3 = self.session.client('s3')
            s3.head_bucket(Bucket=bucket_name)
            logger.info(f"✅ Bucket S3 já existe: {bucket_name}")
            return bucket_name
            
        except s3.exceptions.NoSuchBucket:
            # Criar novo bucket
            if self.region == "us-east-1":
                s3.create_bucket(Bucket=bucket_name)
            else:
                s3.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': self.region}
                )
            
            logger.info(f"✅ Bucket S3 criado: {bucket_name}")
            return bucket_name
    
    def create_sagemaker_domain(self, role_arn: str) -> str:
        """
        Cria domínio SageMaker Studio
        
        Para iniciantes: Domínio é como um "workspace" onde você desenvolve
        """
        logger.info("🏠 Criando domínio SageMaker Studio...")
        
        try:
            # Verificar se domínio já existe
            response = self.sagemaker.describe_domain(DomainName=self.domain_name)
            domain_id = response['DomainId']
            logger.info(f"✅ Domínio já existe: {domain_id}")
            return domain_id
            
        except self.sagemaker.exceptions.ResourceNotFound:
            # Criar novo domínio
            vpc_id = self._get_default_vpc()
            subnet_ids = self._get_default_subnets(vpc_id)
            
            response = self.sagemaker.create_domain(
                DomainName=self.domain_name,
                AuthMode='IAM',
                DefaultUserSettings={
                    'ExecutionRole': role_arn,
                    'JupyterServerAppSettings': {
                        'DefaultResourceSpec': {
                            'InstanceType': 'ml.t3.medium'
                        }
                    },
                    'KernelGatewayAppSettings': {
                        'DefaultResourceSpec': {
                            'InstanceType': 'ml.t3.medium'
                        }
                    }
                },
                VpcId=vpc_id,
                SubnetIds=subnet_ids
            )
            
            domain_id = response['DomainId']
            logger.info(f"✅ Domínio criado: {domain_id}")
            return domain_id
    
    def _get_default_vpc(self) -> str:
        """
        Obtém VPC padrão
        
        Para iniciantes: VPC é como uma "rede privada" na AWS
        """
        ec2 = self.session.client('ec2')
        
        response = ec2.describe_vpcs(
            Filters=[
                {
                    'Name': 'is-default',
                    'Values': ['true']
                }
            ]
        )
        
        if response['Vpcs']:
            return response['Vpcs'][0]['VpcId']
        else:
            # Criar VPC padrão se não existir
            logger.info("📡 Criando VPC padrão...")
            response = ec2.create_default_vpc()
            return response['Vpc']['VpcId']
    
    def _get_default_subnets(self, vpc_id: str) -> List[str]:
        """
        Obtém subnets padrão
        
        Para iniciantes: Subnets são "sub-redes" dentro da VPC
        """
        ec2 = self.session.client('ec2')
        
        response = ec2.describe_subnets(
            Filters=[
                {
                    'Name': 'vpc-id',
                    'Values': [vpc_id]
                }
            ]
        )
        
        return [subnet['SubnetId'] for subnet in response['Subnets'][:2]]  # Pegar 2 subnets
    
    def create_user_profile(self, domain_id: str, username: str = "ai-developer") -> str:
        """
        Cria perfil de usuário no domínio
        
        Para iniciantes: Perfil de usuário é como uma "conta" no workspace
        """
        logger.info(f"👤 Criando perfil de usuário: {username}")
        
        try:
            # Verificar se perfil já existe
            response = self.sagemaker.describe_user_profile(
                DomainId=domain_id,
                UserProfileName=username
            )
            logger.info(f"✅ Perfil de usuário já existe: {username}")
            return username
            
        except self.sagemaker.exceptions.ResourceNotFound:
            # Criar novo perfil
            response = self.sagemaker.create_user_profile(
                DomainId=domain_id,
                UserProfileName=username,
                UserSettings={
                    'ExecutionRole': self._get_execution_role_arn(),
                    'JupyterServerAppSettings': {
                        'DefaultResourceSpec': {
                            'InstanceType': 'ml.t3.medium'
                        }
                    },
                    'KernelGatewayAppSettings': {
                        'DefaultResourceSpec': {
                            'InstanceType': 'ml.t3.medium'
                        }
                    }
                }
            )
            
            logger.info(f"✅ Perfil de usuário criado: {username}")
            return username
    
    def _get_execution_role_arn(self) -> str:
        """
        Obtém ARN da role de execução
        """
        return f"arn:aws:iam::{self.account_id}:role/{self.role_name}"
    
    def create_custom_image(self) -> str:
        """
        Cria imagem customizada com VSCode e extensões
        
        Para iniciantes: Imagem customizada é como um "sistema operacional" personalizado
        """
        logger.info("🐳 Criando imagem customizada...")
        
        # Nome da imagem
        image_name = "lesson8-ai-development"
        
        try:
            # Verificar se imagem já existe
            response = self.ecr.describe_repositories(
                repositoryNames=[image_name]
            )
            repo_uri = response['repositories'][0]['repositoryUri']
            logger.info(f"✅ Imagem já existe: {repo_uri}")
            return repo_uri
            
        except self.ecr.exceptions.RepositoryNotFoundException:
            # Criar repositório ECR
            response = self.ecr.create_repository(
                repositoryName=image_name,
                imageScanningConfiguration={
                    'scanOnPush': True
                }
            )
            repo_uri = response['repository']['repositoryUri']
            
            # Criar Dockerfile
            dockerfile_content = self._create_dockerfile()
            
            # Salvar Dockerfile
            with open("Dockerfile", "w") as f:
                f.write(dockerfile_content)
            
            logger.info(f"✅ Imagem customizada criada: {repo_uri}")
            return repo_uri
    
    def _create_dockerfile(self) -> str:
        """
        Cria Dockerfile para imagem customizada
        
        Para iniciantes: Dockerfile é como uma "receita" para criar a imagem
        """
        return """
# Lesson 8: Custom SageMaker Image with AI Development Tools
FROM public.ecr.aws/sagemaker/studio-jupyter-server:latest

# Instalar dependências do sistema
USER root
RUN apt-get update && apt-get install -y \
    curl \
    git \
    vim \
    htop \
    && rm -rf /var/lib/apt/lists/*

# Instalar Node.js (necessário para extensões VSCode)
RUN curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs

# Instalar code-server (VSCode no browser)
RUN curl -fsSL https://code-server.dev/install.sh | sh

# Configurar VSCode
RUN mkdir -p /home/sagemaker-user/.vscode-server/data/User
COPY vscode/settings.json /home/sagemaker-user/.vscode-server/data/User/settings.json
COPY vscode/extensions.json /home/sagemaker-user/.vscode-server/data/User/extensions.json

# Instalar extensões Python
RUN code-server --install-extension ms-python.python
RUN code-server --install-extension ms-python.vscode-pylance
RUN code-server --install-extension ms-toolsai.jupyter

# Configurar GitHub Copilot (será configurado pelo usuário)
RUN code-server --install-extension GitHub.copilot

# Configurar Cursor (será configurado pelo usuário)
# RUN code-server --install-extension cursor.cursor

# Instalar dependências Python
COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

# Configurar Jupyter
RUN jupyter lab --generate-config
RUN echo "c.ServerApp.allow_origin = '*'" >> /home/sagemaker-user/.jupyter/jupyter_lab_config.py
RUN echo "c.ServerApp.allow_remote_access = True" >> /home/sagemaker-user/.jupyter/jupyter_lab_config.py

# Voltar para usuário sagemaker
USER sagemaker-user

# Expor portas
EXPOSE 8888 8080

# Comando de inicialização
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
"""
    
    def setup_complete_environment(self, username: str = "ai-developer") -> Dict[str, Any]:
        """
        Configura ambiente completo
        
        Para iniciantes: Este método faz tudo automaticamente!
        """
        logger.info("🚀 Iniciando configuração completa do ambiente...")
        
        try:
            # 1. Criar role de execução
            logger.info("\n📋 Passo 1: Criando role de execução...")
            role_arn = self.create_execution_role()
            
            # 2. Criar bucket S3
            logger.info("\n📋 Passo 2: Criando bucket S3...")
            bucket_name = self.create_s3_bucket()
            
            # 3. Criar domínio SageMaker
            logger.info("\n📋 Passo 3: Criando domínio SageMaker...")
            domain_id = self.create_sagemaker_domain(role_arn)
            
            # 4. Criar perfil de usuário
            logger.info("\n📋 Passo 4: Criando perfil de usuário...")
            user_profile = self.create_user_profile(domain_id, username)
            
            # 5. Criar imagem customizada
            logger.info("\n📋 Passo 5: Criando imagem customizada...")
            image_uri = self.create_custom_image()
            
            # Aguardar domínio ficar pronto
            logger.info("\n⏳ Aguardando domínio ficar pronto...")
            self._wait_for_domain(domain_id)
            
            # Obter URL do Studio
            studio_url = self._get_studio_url(domain_id, username)
            
            result = {
                "success": True,
                "domain_id": domain_id,
                "domain_name": self.domain_name,
                "user_profile": user_profile,
                "role_arn": role_arn,
                "bucket_name": bucket_name,
                "image_uri": image_uri,
                "studio_url": studio_url,
                "region": self.region
            }
            
            logger.info("\n🎉 CONFIGURAÇÃO CONCLUÍDA COM SUCESSO!")
            logger.info(f"   Domínio: {domain_id}")
            logger.info(f"   Usuário: {user_profile}")
            logger.info(f"   URL Studio: {studio_url}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Erro durante configuração: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _wait_for_domain(self, domain_id: str, timeout_minutes: int = 30):
        """
        Aguarda domínio ficar pronto
        
        Para iniciantes: Domínio demora alguns minutos para ficar pronto
        """
        start_time = time.time()
        timeout_seconds = timeout_minutes * 60
        
        while time.time() - start_time < timeout_seconds:
            try:
                response = self.sagemaker.describe_domain(DomainId=domain_id)
                status = response['Status']
                
                logger.info(f"   Status do domínio: {status}")
                
                if status == 'InService':
                    logger.info("✅ Domínio está pronto!")
                    return True
                elif status == 'Failed':
                    logger.error("❌ Domínio falhou ao ser criado")
                    return False
                elif status in ['Creating', 'Updating']:
                    time.sleep(30)  # Aguardar 30 segundos
                    continue
                else:
                    logger.warning(f"⚠️ Status inesperado: {status}")
                    time.sleep(30)
                    continue
                    
            except Exception as e:
                logger.error(f"❌ Erro ao verificar status: {e}")
                time.sleep(30)
                continue
        
        logger.error(f"⏰ Timeout: Domínio não ficou pronto em {timeout_minutes} minutos")
        return False
    
    def _get_studio_url(self, domain_id: str, username: str) -> str:
        """
        Obtém URL do SageMaker Studio
        
        Para iniciantes: URL para acessar o ambiente de desenvolvimento
        """
        return f"https://{domain_id}.studio.{self.region}.sagemaker.aws/studio/{username}"

def main():
    """
    Função principal para execução via linha de comando
    """
    parser = argparse.ArgumentParser(description="Configurar SageMaker Studio para ferramentas AI")
    parser.add_argument("--region", default="us-east-1", help="Região AWS")
    parser.add_argument("--username", default="ai-developer", help="Nome do usuário")
    parser.add_argument("--auto-setup", action="store_true", help="Configuração automática completa")
    
    args = parser.parse_args()
    
    # Criar setup
    setup = SageMakerStudioSetup(region=args.region)
    
    if args.auto_setup:
        # Configuração automática completa
        result = setup.setup_complete_environment(args.username)
        
        if result["success"]:
            print("\n🎉 Configuração concluída com sucesso!")
            print(f"URL do Studio: {result['studio_url']}")
            print(f"Domínio: {result['domain_id']}")
            print(f"Usuário: {result['user_profile']}")
        else:
            print(f"\n❌ Configuração falhou: {result['error']}")
            exit(1)
    else:
        print("Use --auto-setup para configuração automática completa")

if __name__ == "__main__":
    main()
