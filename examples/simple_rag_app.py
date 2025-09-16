#!/usr/bin/env python3
"""
Lesson 8: Exemplo de App RAG Simples
Aplicação RAG básica usando Bedrock + LanceDB

Para iniciantes: Este exemplo mostra como criar um app RAG simples
"""

import os
import json
import boto3
import lancedb
import numpy as np
from typing import List, Dict, Any
from datetime import datetime

class SimpleRAGApp:
    """
    Aplicação RAG simples usando Bedrock + LanceDB
    
    Para iniciantes: Esta classe implementa um sistema RAG básico
    """
    
    def __init__(self, region: str = "us-east-1"):
        """
        Inicializa a aplicação RAG
        
        Args:
            region: Região AWS
        """
        self.region = region
        
        # Cliente Bedrock
        self.bedrock = boto3.client('bedrock-runtime', region_name=region)
        
        # Configurações
        self.embedding_model = "amazon.titan-embed-text-v1"
        self.llm_model = "anthropic.claude-3-sonnet-20240229-v1:0"
        
        # Database
        self.db_path = "./simple_rag_db"
        self.db = None
        self.table = None
        
        print(f"🚀 Simple RAG App inicializado")
        print(f"   Região: {region}")
        print(f"   Embedding Model: {self.embedding_model}")
        print(f"   LLM Model: {self.llm_model}")
    
    def setup_database(self):
        """
        Configura banco de dados LanceDB
        
        Para iniciantes: Cria o banco de dados para armazenar documentos
        """
        print("🗄️ Configurando banco de dados...")
        
        try:
            # Conectar ao LanceDB
            self.db = lancedb.connect(self.db_path)
            
            # Verificar se tabela já existe
            try:
                self.table = self.db.open_table("documents")
                print("✅ Tabela 'documents' já existe")
            except:
                # Criar tabela vazia
                schema = {
                    "id": "string",
                    "text": "string",
                    "embedding": "float32[1536]",
                    "metadata": "string",
                    "created_at": "string"
                }
                
                self.table = self.db.create_table("documents", schema=schema)
                print("✅ Tabela 'documents' criada")
            
        except Exception as e:
            print(f"❌ Erro ao configurar banco: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Gera embedding usando Bedrock Titan
        
        Para iniciantes: Converte texto em números que representam o significado
        """
        try:
            # Preparar request
            body = {
                "inputText": text
            }
            
            # Chamar Bedrock
            response = self.bedrock.invoke_model(
                modelId=self.embedding_model,
                body=json.dumps(body),
                contentType="application/json"
            )
            
            # Processar resposta
            response_body = json.loads(response['body'].read())
            embedding = response_body['embedding']
            
            return embedding
            
        except Exception as e:
            print(f"❌ Erro ao gerar embedding: {e}")
            return [0.0] * 1536  # Embedding vazio
    
    def add_document(self, text: str, metadata: Dict[str, Any] = None):
        """
        Adiciona documento ao banco de dados
        
        Para iniciantes: Adiciona um documento ao sistema RAG
        """
        print(f"📄 Adicionando documento...")
        
        try:
            # Gerar embedding
            embedding = self.generate_embedding(text)
            
            # Preparar dados
            doc_id = f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            doc_data = {
                "id": doc_id,
                "text": text,
                "embedding": embedding,
                "metadata": json.dumps(metadata or {}),
                "created_at": datetime.now().isoformat()
            }
            
            # Adicionar à tabela
            self.table.add([doc_data])
            
            print(f"✅ Documento adicionado: {doc_id}")
            
        except Exception as e:
            print(f"❌ Erro ao adicionar documento: {e}")
    
    def search_documents(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Busca documentos similares
        
        Para iniciantes: Encontra documentos relacionados à sua pergunta
        """
        print(f"🔍 Buscando documentos para: '{query}'")
        
        try:
            # Gerar embedding da query
            query_embedding = self.generate_embedding(query)
            
            # Buscar documentos similares
            results = self.table.search(query_embedding).limit(limit).to_list()
            
            print(f"✅ Encontrados {len(results)} documentos")
            return results
            
        except Exception as e:
            print(f"❌ Erro ao buscar documentos: {e}")
            return []
    
    def generate_response(self, query: str, context_docs: List[Dict[str, Any]]) -> str:
        """
        Gera resposta usando Claude
        
        Para iniciantes: Usa Claude para responder baseado nos documentos encontrados
        """
        print("💭 Gerando resposta com Claude...")
        
        try:
            # Preparar contexto
            context = ""
            for i, doc in enumerate(context_docs, 1):
                context += f"Documento {i}:\n{doc['text']}\n\n"
            
            # Preparar prompt
            prompt = f"""Você é um assistente que responde perguntas baseado em documentos fornecidos.

Contexto dos documentos:
{context}

Pergunta: {query}

Instruções:
1. Responda APENAS com base nos documentos fornecidos
2. Se a informação não estiver nos documentos, diga que não encontrou
3. Cite os documentos quando apropriado
4. Seja claro e objetivo

Resposta:"""
            
            # Preparar request para Claude
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "temperature": 0.7,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }
            
            # Chamar Bedrock
            response = self.bedrock.invoke_model(
                modelId=self.llm_model,
                body=json.dumps(body),
                contentType="application/json"
            )
            
            # Processar resposta
            response_body = json.loads(response['body'].read())
            claude_response = response_body['content'][0]['text']
            
            print("✅ Resposta gerada com sucesso!")
            return claude_response
            
        except Exception as e:
            print(f"❌ Erro ao gerar resposta: {e}")
            return f"Erro ao gerar resposta: {e}"
    
    def chat(self, query: str) -> str:
        """
        Função principal de chat
        
        Para iniciantes: Esta função faz tudo: busca documentos e gera resposta
        """
        print(f"\n🤔 Processando: '{query}'")
        
        try:
            # 1. Buscar documentos relevantes
            context_docs = self.search_documents(query)
            
            if not context_docs:
                return "Não encontrei documentos relevantes para sua pergunta."
            
            # 2. Gerar resposta
            response = self.generate_response(query, context_docs)
            
            return response
            
        except Exception as e:
            return f"Erro durante o chat: {e}"
    
    def add_sample_documents(self):
        """
        Adiciona documentos de exemplo
        
        Para iniciantes: Adiciona alguns documentos para testar o sistema
        """
        print("📚 Adicionando documentos de exemplo...")
        
        sample_docs = [
            {
                "text": "Python é uma linguagem de programação de alto nível, interpretada e de propósito geral. Foi criada por Guido van Rossum e lançada pela primeira vez em 1991.",
                "metadata": {"topic": "programming", "language": "python"}
            },
            {
                "text": "Machine Learning é um subcampo da inteligência artificial que se concentra no uso de algoritmos e modelos estatísticos para permitir que sistemas melhorem automaticamente através da experiência.",
                "metadata": {"topic": "ai", "field": "machine_learning"}
            },
            {
                "text": "Amazon Bedrock é um serviço totalmente gerenciado que oferece acesso a modelos de IA generativa através de uma API. Ele permite que desenvolvedores construam e dimensionem aplicações de IA generativa.",
                "metadata": {"topic": "aws", "service": "bedrock"}
            },
            {
                "text": "LanceDB é um banco de dados vetorial de código aberto que permite busca semântica eficiente em grandes conjuntos de dados. É otimizado para aplicações de IA e machine learning.",
                "metadata": {"topic": "database", "type": "vector"}
            },
            {
                "text": "RAG (Retrieval-Augmented Generation) é uma técnica que combina busca de informações com geração de texto. Primeiro busca documentos relevantes, depois usa um modelo de linguagem para gerar respostas baseadas nesses documentos.",
                "metadata": {"topic": "ai", "technique": "rag"}
            }
        ]
        
        for doc in sample_docs:
            self.add_document(doc["text"], doc["metadata"])
        
        print("✅ Documentos de exemplo adicionados!")

def main():
    """
    Função principal para demonstração
    """
    print("🚀 Iniciando Simple RAG App...")
    
    try:
        # Criar app
        app = SimpleRAGApp()
        
        # Configurar banco
        app.setup_database()
        
        # Adicionar documentos de exemplo
        app.add_sample_documents()
        
        # Exemplos de chat
        print("\n" + "="*60)
        print("💬 EXEMPLOS DE CHAT")
        print("="*60)
        
        queries = [
            "O que é Python?",
            "Como funciona Machine Learning?",
            "O que é Amazon Bedrock?",
            "Explique o que é RAG"
        ]
        
        for query in queries:
            print(f"\n👤 Pergunta: {query}")
            response = app.chat(query)
            print(f"🤖 Resposta: {response}")
            print("-" * 60)
        
        print("\n🎉 Demonstração concluída!")
        
    except Exception as e:
        print(f"❌ Erro na demonstração: {e}")

if __name__ == "__main__":
    main()
