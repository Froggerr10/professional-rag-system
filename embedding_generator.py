"""
Embedding Generator - Converte chunks em vetores matemáticos
David's RAG System - Fase 3: Vetorização e Armazenamento

Por que embeddings?
- LLMs não entendem texto diretamente, precisam de números
- Embeddings capturam o SIGNIFICADO semântico do texto
- Permitem busca por similaridade matemática
- São a ponte entre texto humano e processamento de máquina
"""

import json
import yaml
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import Chroma
from langchain.schema import Document
from openai import OpenAI
import google.generativeai as genai
from rich.console import Console
from rich.progress import track
from rich.table import Table
import time
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()

console = Console()

class EmbeddingGenerator:
    """
    Gera embeddings para chunks usando diferentes provedores.
    
    Filosofia: Testar diferentes modelos de embedding e 
    medir qual funciona melhor para seu tipo de conteúdo.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.embedding_config = self.config['embeddings']
        self.vector_db_config = self.config['vector_db']
        
        # Inicializa cliente de embeddings
        self.embedding_client = self._setup_embedding_client()
        
        # Inicializa banco vetorial
        self.vector_store = self._setup_vector_store()
    
    def _setup_embedding_client(self):
        """
        Configura o cliente de embeddings baseado na configuração.
        """
        provider = self.embedding_config['provider']
        
        if provider == "openai":
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                raise ValueError("OPENAI_API_KEY não encontrada no arquivo .env")
            
            return OpenAIEmbeddings(
                model=self.embedding_config['model'],
                openai_api_key=api_key
            )
        
        elif provider == "gemini":
            api_key = os.getenv('GEMINI_API_KEY')
            if not api_key:
                raise ValueError("GEMINI_API_KEY não encontrada no arquivo .env")
            
            genai.configure(api_key=api_key)
            return genai  # Será usado diretamente nas funções
        
        else:
            raise ValueError(f"Provider de embedding não suportado: {provider}")
    
    def _setup_vector_store(self):
        """
        Configura o banco de dados vetorial.
        """
        if self.vector_db_config['type'] == 'chroma':
            # ChromaDB local
            persist_dir = Path(self.vector_db_config['persist_directory'])
            persist_dir.mkdir(parents=True, exist_ok=True)
            
            client = chromadb.PersistentClient(
                path=str(persist_dir),
                settings=Settings(anonymized_telemetry=False)
            )
            
            return client
        
        else:
            raise ValueError(f"Tipo de banco vetorial não suportado: {self.vector_db_config['type']}")
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Gera embeddings para uma lista de textos.
        
        Por que batch?
        - Mais eficiente que processar um por vez
        - Reduz número de chamadas API
        - Melhores limites de rate limiting
        """
        if self.embedding_config['provider'] == "openai":
            # OpenAI processa batches automaticamente
            embeddings = self.embedding_client.embed_documents(texts)
            return embeddings
        
        elif self.embedding_config['provider'] == "gemini":
            embeddings = []
            for text in texts:
                try:
                    # Gemini precisa ser processado um por vez
                    result = genai.embed_content(
                        model="models/embedding-001",
                        content=text,
                        task_type="retrieval_document"
                    )
                    embeddings.append(result['embedding'])
                    time.sleep(0.1)  # Rate limiting gentil
                    
                except Exception as e:
                    console.print(f"[red]Erro gerando embedding: {e}[/red]")
                    # Embedding zero como fallback
                    embeddings.append([0.0] * 768)  # Gemini usa 768 dimensões
            
            return embeddings
    
    def create_collection(self, collection_name: str, chunks: List[Dict]) -> bool:
        """
        Cria uma coleção no banco vetorial com os chunks.
        
        Por que coleções separadas?
        - Permite testar diferentes estratégias de chunking
        - Facilita comparação de performance
        - Organização limpa dos experimentos
        """
        try:
            console.print(f"[blue]📊 Criando coleção: {collection_name}[/blue]")
            
            # Prepara textos e metadados
            texts = [chunk['content'] for chunk in chunks]
            metadatas = [chunk['metadata'] for chunk in chunks]
            ids = [f"{collection_name}_{i}" for i in range(len(chunks))]
            
            console.print(f"[blue]🔢 Gerando {len(texts)} embeddings...[/blue]")
            
            # Gera embeddings
            embeddings = self.generate_embeddings_batch(texts)
            
            # Cria/substitui coleção
            try:
                self.vector_store.delete_collection(collection_name)
            except:
                pass  # Coleção não existia
            
            collection = self.vector_store.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}  # Usa similaridade cosine
            )
            
            # Adiciona documentos em batches
            batch_size = 100  # ChromaDB recomenda batches menores
            
            for i in track(range(0, len(texts), batch_size), 
                          description=f"Inserindo em {collection_name}..."):
                batch_end = min(i + batch_size, len(texts))
                
                collection.add(
                    documents=texts[i:batch_end],
                    embeddings=embeddings[i:batch_end],
                    metadatas=metadatas[i:batch_end],
                    ids=ids[i:batch_end]
                )
            
            console.print(f"[green]✅ Coleção {collection_name} criada com {len(texts)} documentos[/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]❌ Erro criando coleção {collection_name}: {e}[/red]")
            return False
    
    def process_all_chunk_files(self, chunks_dir: str) -> Dict[str, Any]:
        """
        Processa todos os arquivos de chunks e cria coleções correspondentes.
        """
        chunks_path = Path(chunks_dir)
        
        if not chunks_path.exists():
            console.print(f"[red]❌ Diretório de chunks não encontrado: {chunks_dir}[/red]")
            return {}
        
        # Encontra todos os arquivos de chunks
        chunk_files = list(chunks_path.glob("chunks_*.json"))
        
        if not chunk_files:
            console.print(f"[red]❌ Nenhum arquivo de chunks encontrado em {chunks_dir}[/red]")
            return {}
        
        console.print(f"[blue]📁 Encontrados {len(chunk_files)} arquivos de chunks[/blue]")
        
        results = {}
        
        for chunk_file in track(chunk_files, description="Processando arquivos de chunks..."):
            # Extrai nome da estratégia do nome do arquivo
            strategy_name = chunk_file.stem.replace("chunks_", "")
            
            try:
                # Carrega chunks
                with open(chunk_file, 'r', encoding='utf-8') as f:
                    chunks = json.load(f)
                
                console.print(f"[blue]📄 Processando {strategy_name}: {len(chunks)} chunks[/blue]")
                
                # Cria coleção
                success = self.create_collection(strategy_name, chunks)
                
                if success:
                    results[strategy_name] = {
                        'status': 'success',
                        'chunk_count': len(chunks),
                        'collection_name': strategy_name,
                        'embedding_model': f"{self.embedding_config['provider']}:{self.embedding_config['model']}"
                    }
                else:
                    results[strategy_name] = {
                        'status': 'failed',
                        'error': 'Falha na criação da coleção'
                    }
                    
            except Exception as e:
                console.print(f"[red]❌ Erro processando {chunk_file}: {e}[/red]")
                results[strategy_name] = {
                    'status': 'failed',
                    'error': str(e)
                }
        
        return results
    
    def test_retrieval(self, collection_name: str, query: str, k: int = 5) -> List[Dict]:
        """
        Testa a recuperação de documentos para uma query.
        
        Útil para debug e verificação se os embeddings estão funcionando.
        """
        try:
            collection = self.vector_store.get_collection(collection_name)
            
            # Gera embedding da query
            query_embedding = self.generate_embeddings_batch([query])[0]
            
            # Busca documentos similares
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Formata resultados
            formatted_results = []
            for i, (doc, metadata, distance) in enumerate(zip(
                results['documents'][0],
                results['metadatas'][0], 
                results['distances'][0]
            )):
                formatted_results.append({
                    'rank': i + 1,
                    'content': doc[:200] + "..." if len(doc) > 200 else doc,
                    'metadata': metadata,
                    'similarity_score': round(1 - distance, 4),  # Converte distância para similaridade
                    'distance': round(distance, 4)
                })
            
            return formatted_results
            
        except Exception as e:
            console.print(f"[red]❌ Erro testando retrieval: {e}[/red]")
            return []
    
    def show_collections_summary(self):
        """
        Mostra resumo de todas as coleções criadas.
        """
        try:
            collections = self.vector_store.list_collections()
            
            if not collections:
                console.print("[yellow]⚠️  Nenhuma coleção encontrada[/yellow]")
                return
            
            table = Table(title="🗃️  Coleções no Banco Vetorial")
            table.add_column("Coleção", style="cyan")
            table.add_column("Documentos", style="magenta")
            table.add_column("Última Modificação", style="green")
            
            for collection in collections:
                col_obj = self.vector_store.get_collection(collection.name)
                count = col_obj.count()
                
                table.add_row(
                    collection.name,
                    str(count),
                    "Recente"  # ChromaDB não expõe timestamp facilmente
                )
            
            console.print(table)
            
        except Exception as e:
            console.print(f"[red]❌ Erro listando coleções: {e}[/red]")

def main():
    """
    Função principal para testar o gerador de embeddings.
    """
    console.print("[bold blue]🔢 RAG Embedding Generator - Iniciando...[/bold blue]")
    
    # Verifica se existem chunks
    chunks_dir = "./data/chunks/"
    if not Path(chunks_dir).exists():
        console.print("[red]❌ Diretório de chunks não encontrado![/red]")
        console.print("[yellow]Execute primeiro: python chunking_engine.py[/yellow]")
        return
    
    try:
        # Inicializa gerador
        generator = EmbeddingGenerator()
        
        # Processa todos os arquivos de chunks
        results = generator.process_all_chunk_files(chunks_dir)
        
        # Salva resultados
        results_path = Path("./results/")
        results_path.mkdir(parents=True, exist_ok=True)
        
        with open(results_path / "embedding_results.json", 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        # Mostra resumo
        console.print("\n[bold blue]📊 Resumo dos Embeddings:[/bold blue]")
        for strategy, result in results.items():
            if result['status'] == 'success':
                console.print(f"[green]✅ {strategy}:[/green] {result['chunk_count']} embeddings criados")
            else:
                console.print(f"[red]❌ {strategy}:[/red] {result['error']}")
        
        # Mostra coleções
        generator.show_collections_summary()
        
        # Teste rápido de retrieval
        if results:
            first_collection = next(iter(results.keys()))
            console.print(f"\n[bold blue]🔍 Teste de Retrieval na coleção '{first_collection}':[/bold blue]")
            
            test_results = generator.test_retrieval(
                collection_name=first_collection,
                query="O que é RAG?",
                k=3
            )
            
            for result in test_results:
                console.print(f"[green]#{result['rank']}:[/green] Similaridade {result['similarity_score']}")
                console.print(f"[dim]{result['content']}[/dim]\n")
        
        console.print("[bold green]✅ Embeddings gerados com sucesso![/bold green]")
        
    except Exception as e:
        console.print(f"[red]❌ Erro durante execução: {e}[/red]")
        console.print("[yellow]⚠️  Verifique se suas API keys estão configuradas no arquivo .env[/yellow]")

if __name__ == "__main__":
    main()