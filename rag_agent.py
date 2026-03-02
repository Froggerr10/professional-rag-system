do Interativo[/bold blue]\n"
            "Digite suas perguntas ou 'quit' para sair\n"
            "Comandos especiais:\n"
            "- '/collections' - lista coleções disponíveis\n"
            "- '/config [nome]' - muda configuração de retrieval\n"
            "- '/collection [nome]' - muda coleção ativa",
            title="🚀 RAG Chat"
        ))
        
        # Configurações padrão
        current_collection = None
        current_config = "standard_conservative"
        
        # Lista coleções disponíveis
        collections = self.vector_store.list_collections()
        if collections:
            current_collection = collections[0].name
            console.print(f"[green]✅ Coleção ativa: {current_collection}[/green]")
            console.print(f"[green]✅ Configuração ativa: {current_config}[/green]")
        else:
            console.print("[red]❌ Nenhuma coleção encontrada![/red]")
            return
        
        while True:
            try:
                user_input = console.input("\n[bold yellow]Você:[/bold yellow] ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'sair']:
                    console.print("[bold blue]👋 Até mais![/bold blue]")
                    break
                
                # Comandos especiais
                if user_input.startswith('/'):
                    if user_input == '/collections':
                        console.print("[blue]📚 Coleções disponíveis:[/blue]")
                        for i, col in enumerate(collections):
                            status = "✅ ATIVA" if col.name == current_collection else ""
                            console.print(f"  {i+1}. {col.name} {status}")
                        continue
                    
                    elif user_input.startswith('/config '):
                        new_config = user_input[8:].strip()
                        if new_config in self.retrieval_configs:
                            current_config = new_config
                            console.print(f"[green]✅ Configuração alterada para: {current_config}[/green]")
                        else:
                            console.print(f"[red]❌ Configuração não encontrada. Disponíveis: {list(self.retrieval_configs.keys())}[/red]")
                        continue
                    
                    elif user_input.startswith('/collection '):
                        new_collection = user_input[12:].strip()
                        collection_names = [col.name for col in collections]
                        if new_collection in collection_names:
                            current_collection = new_collection
                            console.print(f"[green]✅ Coleção alterada para: {current_collection}[/green]")
                        else:
                            console.print(f"[red]❌ Coleção não encontrada. Disponíveis: {collection_names}[/red]")
                        continue
                    
                    else:
                        console.print("[red]❌ Comando não reconhecido[/red]")
                        continue
                
                if not user_input:
                    continue
                
                # Processa pergunta
                result = self.ask(user_input, current_collection, current_config)
                
                if 'error' in result:
                    console.print(f"[red]❌ Erro: {result['error']}[/red]")
                    continue
                
                # Mostra resposta
                console.print(f"\n[bold green]🤖 RAG Agent:[/bold green]")
                console.print(Panel(
                    Markdown(result['answer']),
                    title=f"Resposta (Confiança: {result['confidence']:.1%})"
                ))
                
                # Mostra informações de retrieval
                info = result['retrieval_info']
                console.print(f"[dim]📊 {info['documents_found']} docs encontrados | "
                            f"Similaridade média: {info['avg_similarity']:.3f}[/dim]")
                
                # Mostra fontes
                if result['sources']:
                    console.print("\n[blue]📚 Fontes:[/blue]")
                    for source in result['sources']:
                        page_info = f" (pág. {source['page']})" if source['page'] else ""
                        console.print(f"  • {source['source']}{page_info} - "
                                    f"Similaridade: {source['similarity']:.3f}")
                
            except KeyboardInterrupt:
                console.print("\n[bold blue]👋 Interrompido pelo usuário. Até mais![/bold blue]")
                break
            except Exception as e:
                console.print(f"[red]❌ Erro inesperado: {e}[/red]")

def main():
    """
    Função principal - demonstra o RAG Agent.
    """
    console.print("[bold blue]🤖 RAG Agent - Iniciando...[/bold blue]")
    
    try:
        # Inicializa agente
        agent = RAGAgent()
        
        # Verifica se há coleções disponíveis
        collections = agent.vector_store.list_collections()
        if not collections:
            console.print("[red]❌ Nenhuma coleção encontrada no banco vetorial![/red]")
            console.print("[yellow]Execute primeiro: python embedding_generator.py[/yellow]")
            return
        
        console.print(f"[green]✅ {len(collections)} coleção(ões) encontrada(s)[/green]")
        
        # Exemplo de perguntas automáticas
        example_queries = [
            "O que é RAG?",
            "Quais são as vantagens do RAG?",
            "Como funciona o processo de retrieval?",
            "Quais são os desafios do RAG?"
        ]
        
        console.print("\n[bold blue]🧪 Testando com perguntas de exemplo:[/bold blue]")
        
        for query in example_queries:
            result = agent.ask(query)
            
            if 'error' not in result:
                console.print(Panel(
                    f"**P:** {query}\n\n**R:** {result['answer'][:200]}{'...' if len(result['answer']) > 200 else ''}",
                    title=f"Confiança: {result['confidence']:.1%}"
                ))
            else:
                console.print(f"[red]❌ {query}: {result['error']}[/red]")
        
        # Pergunta se quer entrar no modo interativo
        console.print("\n[bold yellow]💬 Deseja entrar no modo interativo? (s/n):[/bold yellow]", end=" ")
        choice = input().strip().lower()
        
        if choice in ['s', 'sim', 'y', 'yes']:
            agent.interactive_mode()
        else:
            console.print("[bold blue]✅ Teste concluído![/bold blue]")
            
    except Exception as e:
        console.print(f"[red]❌ Erro inicializando RAG Agent: {e}[/red]")
        console.print("[yellow]⚠️  Verifique se suas API keys estão configuradas no arquivo .env[/yellow]")

if __name__ == "__main__":
    main()