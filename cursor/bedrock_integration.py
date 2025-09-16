#!/usr/bin/env python3
"""
Lesson 8: Cursor + Bedrock Integration
Integração do Cursor com Amazon Bedrock como fonte de AI

Para iniciantes: Este script configura o Cursor para usar Bedrock em vez de OpenAI
"""

import os
import json
import boto3
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CursorBedrockIntegration:
    """
    Classe para integrar Cursor com Amazon Bedrock
    
    Para iniciantes: Esta classe configura o Cursor para usar Bedrock como fonte de AI
    """
    
    def __init__(self, region: str = "us-east-1"):
        """
        Inicializa a integração Cursor + Bedrock
        
        Args:
            region: Região AWS
        """
        self.region = region
        self.session = boto3.Session(region_name=region)
        
        # Cliente Bedrock
        self.bedrock = self.session.client('bedrock-runtime')
        
        # Configurações
        self.home_dir = os.path.expanduser("~")
        self.cursor_config_dir = os.path.join(self.home_dir, ".cursor")
        self.cursor_config_file = os.path.join(self.cursor_config_dir, "config.json")
        
        logger.info(f"🚀 Cursor + Bedrock Integration inicializado")
        logger.info(f"   Região: {region}")
        logger.info(f"   Config: {self.cursor_config_file}")
    
    def check_bedrock_access(self) -> Dict[str, Any]:
        """
        Verifica acesso ao Bedrock
        
        Para iniciantes: Verifica se você pode usar o Bedrock
        """
        logger.info("🔍 Verificando acesso ao Bedrock...")
        
        try:
            # Listar modelos disponíveis
            response = self.bedrock.list_foundation_models()
            models = response['modelSummaries']
            
            # Filtrar modelos Claude
            claude_models = [
                model for model in models 
                if 'claude' in model['modelId'].lower()
            ]
            
            logger.info(f"✅ Acesso ao Bedrock confirmado")
            logger.info(f"   Total de modelos: {len(models)}")
            logger.info(f"   Modelos Claude: {len(claude_models)}")
            
            return {
                "access_granted": True,
                "total_models": len(models),
                "claude_models": len(claude_models),
                "available_models": [model['modelId'] for model in claude_models[:5]]
            }
            
        except Exception as e:
            logger.error(f"❌ Erro ao acessar Bedrock: {e}")
            return {
                "access_granted": False,
                "error": str(e)
            }
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """
        Obtém modelos disponíveis no Bedrock
        
        Para iniciantes: Lista os modelos de AI que você pode usar
        """
        logger.info("📋 Obtendo modelos disponíveis...")
        
        try:
            response = self.bedrock.list_foundation_models()
            models = response['modelSummaries']
            
            # Filtrar modelos relevantes para Cursor
            relevant_models = []
            for model in models:
                if any(keyword in model['modelId'].lower() for keyword in ['claude', 'gpt', 'llama']):
                    relevant_models.append({
                        "model_id": model['modelId'],
                        "model_name": model['modelName'],
                        "provider": model['providerName'],
                        "input_modalities": model.get('inputModalities', []),
                        "output_modalities": model.get('outputModalities', [])
                    })
            
            logger.info(f"✅ {len(relevant_models)} modelos relevantes encontrados")
            return relevant_models
            
        except Exception as e:
            logger.error(f"❌ Erro ao obter modelos: {e}")
            return []
    
    def create_cursor_config(self, model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0") -> bool:
        """
        Cria configuração do Cursor para usar Bedrock
        
        Para iniciantes: Configura o Cursor para usar Bedrock em vez de OpenAI
        """
        logger.info(f"⚙️ Criando configuração do Cursor para modelo: {model_id}")
        
        try:
            # Criar diretório de configuração
            os.makedirs(self.cursor_config_dir, exist_ok=True)
            
            # Configuração do Cursor
            cursor_config = {
                "ai": {
                    "provider": "bedrock",
                    "model": model_id,
                    "region": self.region,
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "stream": True
                },
                "bedrock": {
                    "region": self.region,
                    "model_id": model_id,
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "top_p": 0.9
                },
                "features": {
                    "code_completion": True,
                    "chat": True,
                    "refactoring": True,
                    "debugging": True,
                    "documentation": True
                },
                "ui": {
                    "theme": "dark",
                    "font_size": 14,
                    "show_suggestions": True,
                    "auto_complete": True
                }
            }
            
            # Salvar configuração
            with open(self.cursor_config_file, "w") as f:
                json.dump(cursor_config, f, indent=2)
            
            logger.info("✅ Configuração do Cursor criada!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar configuração: {e}")
            return False
    
    def test_bedrock_model(self, model_id: str, test_prompt: str = "Hello, how are you?") -> Dict[str, Any]:
        """
        Testa modelo Bedrock
        
        Para iniciantes: Testa se o modelo está funcionando
        """
        logger.info(f"🧪 Testando modelo: {model_id}")
        
        try:
            # Preparar request
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 100,
                "temperature": 0.7,
                "messages": [
                    {
                        "role": "user",
                        "content": test_prompt
                    }
                ]
            }
            
            # Chamar Bedrock
            response = self.bedrock.invoke_model(
                modelId=model_id,
                body=json.dumps(body),
                contentType="application/json"
            )
            
            # Processar resposta
            response_body = json.loads(response['body'].read())
            claude_response = response_body['content'][0]['text']
            
            logger.info("✅ Modelo testado com sucesso!")
            logger.info(f"   Resposta: {claude_response[:100]}...")
            
            return {
                "success": True,
                "model_id": model_id,
                "response": claude_response,
                "tokens_used": response_body.get('usage', {}).get('total_tokens', 0)
            }
            
        except Exception as e:
            logger.error(f"❌ Erro ao testar modelo: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def setup_environment_variables(self) -> bool:
        """
        Configura variáveis de ambiente
        
        Para iniciantes: Configura variáveis que o Cursor precisa
        """
        logger.info("🌍 Configurando variáveis de ambiente...")
        
        try:
            # Variáveis de ambiente
            env_vars = {
                "AWS_DEFAULT_REGION": self.region,
                "CURSOR_AI_PROVIDER": "bedrock",
                "CURSOR_BEDROCK_MODEL": "anthropic.claude-3-sonnet-20240229-v1:0",
                "CURSOR_MAX_TOKENS": "4000",
                "CURSOR_TEMPERATURE": "0.7"
            }
            
            # Adicionar ao .bashrc
            bashrc_file = os.path.join(self.home_dir, ".bashrc")
            
            with open(bashrc_file, "a") as f:
                f.write("\n# Cursor + Bedrock Integration\n")
                for key, value in env_vars.items():
                    f.write(f"export {key}={value}\n")
            
            logger.info("✅ Variáveis de ambiente configuradas!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao configurar variáveis: {e}")
            return False
    
    def create_cursor_shortcuts(self) -> bool:
        """
        Cria shortcuts personalizados para Cursor
        
        Para iniciantes: Cria atalhos de teclado para funcionalidades AI
        """
        logger.info("⌨️ Criando shortcuts personalizados...")
        
        try:
            # Shortcuts do Cursor
            shortcuts = {
                "cursor.chat": "Ctrl+K",
                "cursor.complete": "Ctrl+Space",
                "cursor.refactor": "Ctrl+Shift+R",
                "cursor.debug": "Ctrl+Shift+D",
                "cursor.document": "Ctrl+Shift+Doc"
            }
            
            # Salvar shortcuts
            shortcuts_file = os.path.join(self.cursor_config_dir, "shortcuts.json")
            with open(shortcuts_file, "w") as f:
                json.dump(shortcuts, f, indent=2)
            
            logger.info("✅ Shortcuts personalizados criados!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar shortcuts: {e}")
            return False
    
    def setup_complete(self, model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0") -> Dict[str, Any]:
        """
        Configuração completa do Cursor + Bedrock
        
        Para iniciantes: Este método faz tudo automaticamente!
        """
        logger.info("🚀 Iniciando configuração completa do Cursor + Bedrock...")
        
        try:
            # 1. Verificar acesso ao Bedrock
            logger.info("\n📋 Passo 1: Verificando acesso ao Bedrock...")
            bedrock_access = self.check_bedrock_access()
            
            if not bedrock_access["access_granted"]:
                return {
                    "success": False,
                    "error": "Acesso ao Bedrock negado",
                    "details": bedrock_access
                }
            
            # 2. Testar modelo
            logger.info("\n📋 Passo 2: Testando modelo...")
            model_test = self.test_bedrock_model(model_id)
            
            if not model_test["success"]:
                return {
                    "success": False,
                    "error": "Modelo não está funcionando",
                    "details": model_test
                }
            
            # 3. Criar configuração do Cursor
            logger.info("\n📋 Passo 3: Criando configuração do Cursor...")
            if not self.create_cursor_config(model_id):
                return {
                    "success": False,
                    "error": "Falha ao criar configuração"
                }
            
            # 4. Configurar variáveis de ambiente
            logger.info("\n📋 Passo 4: Configurando variáveis de ambiente...")
            if not self.setup_environment_variables():
                return {
                    "success": False,
                    "error": "Falha ao configurar variáveis"
                }
            
            # 5. Criar shortcuts
            logger.info("\n📋 Passo 5: Criando shortcuts...")
            if not self.create_cursor_shortcuts():
                return {
                    "success": False,
                    "error": "Falha ao criar shortcuts"
                }
            
            logger.info("\n🎉 CONFIGURAÇÃO CONCLUÍDA COM SUCESSO!")
            logger.info("✅ Cursor + Bedrock está pronto para uso!")
            
            return {
                "success": True,
                "message": "Cursor + Bedrock configurado com sucesso",
                "model_id": model_id,
                "region": self.region,
                "config_file": self.cursor_config_file
            }
            
        except Exception as e:
            logger.error(f"❌ Erro durante configuração: {e}")
            return {
                "success": False,
                "error": str(e)
            }

def main():
    """
    Função principal para execução via linha de comando
    """
    import argparse
    
    parser = argparse.ArgumentParser(description="Configurar Cursor + Bedrock")
    parser.add_argument("--region", default="us-east-1", help="Região AWS")
    parser.add_argument("--model", default="anthropic.claude-3-sonnet-20240229-v1:0", help="ID do modelo")
    parser.add_argument("--auto-setup", action="store_true", help="Configuração automática completa")
    parser.add_argument("--test", action="store_true", help="Apenas testar modelo")
    parser.add_argument("--list-models", action="store_true", help="Listar modelos disponíveis")
    
    args = parser.parse_args()
    
    # Criar integração
    integration = CursorBedrockIntegration(region=args.region)
    
    if args.auto_setup:
        # Configuração automática completa
        result = integration.setup_complete(args.model)
        
        if result["success"]:
            print("\n🎉 Cursor + Bedrock configurado com sucesso!")
            print(f"Modelo: {result['model_id']}")
            print(f"Região: {result['region']}")
        else:
            print(f"\n❌ Configuração falhou: {result['error']}")
            exit(1)
            
    elif args.test:
        # Apenas testar modelo
        result = integration.test_bedrock_model(args.model)
        print(json.dumps(result, indent=2))
        
    elif args.list_models:
        # Listar modelos
        models = integration.get_available_models()
        print(json.dumps(models, indent=2))
        
    else:
        print("Use --auto-setup para configuração automática completa")
        print("Use --test para testar modelo")
        print("Use --list-models para listar modelos disponíveis")

if __name__ == "__main__":
    main()
