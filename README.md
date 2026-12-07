# PathLab — PRM & Graph Simulator

**Planejamento de Caminhos para Robôs Móveis com Grafos e PRM Simplificado**

Projeto acadêmico da **Universidade Federal do Amazonas (UFAM)**, **Instituto de Ciências Exatas e Tecnologia (ICET)**, curso de **Engenharia de Software**, disciplina de **Algoritmos e Estruturas de Dados II (AED II)**.

O PathLab simula um ambiente cartesiano de 100 × 100 unidades com obstáculos retangulares. O objetivo é modelar a navegação de um robô como um problema de grafos e observar como a amostragem e a estratégia de busca afetam a rota de S até G.

## Funcionalidades

- **Tutorial guiado.** Use o botão **Tutorial** no cabeçalho para percorrer os controles em destaque. Avance, volte ou saia do tour a qualquer momento.
- **Simulador.** Abra o painel recolhível no topo para configurar a seed, a quantidade de obstáculos, as posições de S e G, o número de amostras N e o número de vizinhos k. Gere e valide o mapa, construa o PRM e execute as buscas por etapa ou em uma simulação completa.
- **Editor de obstáculos.** Clique em um retângulo no mapa e arraste-o para mover. Use as alças dos cantos para redimensionar ou clique em **Excluir obstáculo**. O painel de campos permite ajustes exatos de X, Y, largura e altura. A cada edição, o simulador valida o mapa, recalcula as rotas e atualiza os experimentos já iniciados. Se a edição bloquear a passagem, o mapa continua disponível para novos ajustes.
- **Comparação de buscas.** Compare BFS, DFS e Dijkstra no mesmo grafo. Examine mapas lado a lado, ordens de visita, sequências dos caminhos, distâncias, tempos e contagens de vértices e arestas.
- **Experimentos.** Execute N = 50, 100, 200 e 500 no mesmo ambiente com amostras cumulativas. Consulte a tabela e os gráficos e baixe os resultados em CSV e os parâmetros em JSON.
- **Imagens.** Exporte em PNG a 240 dpi o mapa de obstáculos, o roadmap, os caminhos encontrados e a comparação das buscas.

A primeira abertura executa a simulação padrão. A **seed oficial do grupo é 107**. Os demais valores iniciais são S = (5, 5), G = (95, 95), 10 obstáculos com lados de 8 a 20 unidades, N = 100 e k = 5.

## Instalação e execução

Use **Python 3.11 ou superior**. Execute os comandos na raiz do repositório. A instalação abaixo usa os pacotes da sua conta, sem precisar de um ambiente virtual.

### Windows (VS Code ou PowerShell)

No **VS Code**, abra a pasta `PathLab-PRM-Graph-Simulator`, vá a **Terminal → Novo Terminal** e selecione o perfil **PowerShell**. Se estiver usando o **PowerShell** fora do VS Code, entre na pasta do projeto, onde estão `main.py` e `requirements.txt`. Substitua o caminho abaixo pelo caminho da sua cópia.

```powershell
Set-Location -LiteralPath "C:\caminho\para\PathLab-PRM-Graph-Simulator"
```

Confira a versão do Python, instale as dependências e inicie o simulador.

```powershell
py -3.14 --version
py -3.14 -m pip install --user -r requirements.txt
py -3.14 -m streamlit run main.py
```

Os comandos usam o Python 3.14. Se você já tiver outra versão compatível, liste as versões instaladas com `py -0p` e ajuste `-3.14` em todos os comandos. Se o comando `py` estiver indisponível, confira `python --version` e substitua `py -3.14` por `python` se ele apontar para o Python 3.11 ou superior.

Abra `http://localhost:8501` no navegador. Para encerrar o simulador, pressione `Ctrl+C` no terminal. Nas próximas vezes, basta entrar na pasta do projeto e repetir o comando do Streamlit.

Para executar os testes, rode `py -3.14 -m pytest` em outro terminal aberto na pasta do projeto, usando a mesma versão do Python.

### Linux

```bash
python3 --version
python3 -m pip install --user -r requirements.txt
python3 -m streamlit run main.py
```

Se o `pip` reportar `externally-managed-environment`, instale as dependências numa pasta local do projeto e indique essa pasta ao Python na execução.

```bash
python3 -m pip install --target .dependencias -r requirements.txt
PYTHONPATH="$PWD/.dependencias${PYTHONPATH:+:$PYTHONPATH}" python3 -m streamlit run main.py
```

Para testar, use `python3 -m pytest` e reaplique o mesmo `PYTHONPATH` se tiver usado `.dependencias`.

O endereço local padrão é `http://localhost:8501`. Se a porta 8501 já estiver ocupada, acrescente `--server.port 8502` ao comando de execução e abra `http://localhost:8502`.

O projeto usa a biblioteca padrão para os algoritmos e a medição de tempo, Streamlit para a interface, Matplotlib para as figuras, Pandas para as tabelas e Pytest para os testes.

## Estrutura

```text
.
├── main.py               # Interface Streamlit e estado da sessão
├── editor_mapa.py        # Seleção e manipulação direta dos obstáculos
├── tutorial.py           # Etapas e destaque dos controles no tutorial
├── mapa.py               # Obstáculos, colisões e validação em grade
├── grafo.py              # Grafo ponderado e listas de adjacência
├── prm.py                # Amostragem e montagem do roadmap
├── buscas.py             # BFS, DFS, Dijkstra, caminhos e métricas
├── visualizacao.py       # Mapas, gráficos e imagens PNG
├── experimentos.py       # Execuções cumulativas e exportação de parâmetros
├── config.py             # Valores padrão
├── requirements.txt
├── .gitignore
├── .streamlit/
│   └── config.toml       # Tema escuro do aplicativo
├── resultados/
│   └── .gitkeep          # Pasta para organizar exportações locais
├── docs/
│   ├── metodologia.md
│   └── relatorio_pathlab.pdf # Relatório acadêmico com resultados e discussão
├── imagens/             # Mapa, PRM e caminhos da rodada oficial
└── tests/
    ├── test_mapa.py
    ├── test_grafo.py
    ├── test_prm.py
    ├── test_buscas.py
    ├── test_experimentos.py
    └── test_interface.py
```

## Algoritmos e restrições

1. **Mapa.** Sorteia os obstáculos com a seed informada e testa S → G numa grade auxiliar de uma unidade. O gerador tenta novamente caso a grade não encontre uma rota.
2. **PRM.** Usa um gerador pseudoaleatório independente para amostrar posições livres. Para cada amostra, S e G, testa os k vizinhos mais próximos e aceita as conexões livres. A interseção geométrica detecta também o contato com as bordas dos obstáculos.
3. **Grafo.** Guarda os vizinhos numa lista de adjacência própria. Toda aresta é bidirecional e tem como peso a distância euclidiana entre as extremidades.
4. **Buscas.** A BFS usa uma fila e minimiza o número de arestas do caminho. A DFS usa uma pilha e segue cada ramo em profundidade. Dijkstra usa uma fila de prioridade e minimiza a soma dos pesos das arestas. As três buscas trabalham no mesmo grafo e reconstroem o caminho pelos predecessores.

Os algoritmos são implementados manualmente, sem bibliotecas prontas de grafos, buscas ou planejamento de caminhos. A validação por grade aproxima o espaço contínuo e pode descartar passagens estreitas. Um mapa validado pode gerar um PRM desconectado, dependendo das amostras e de k. O modelo considera o robô como um ponto. Veja os critérios de medição e as limitações na [metodologia](docs/metodologia.md).

## Integrantes

Arthur Djan
Jeziel Monteiro
Oliviê Miranda

## Relatório e imagens

O [relatório acadêmico](docs/relatorio_pathlab.pdf) apresenta a implementação, os experimentos com N = 50, 100, 200 e 500, as tabelas e os gráficos e a discussão dos resultados. Também inclui uma comparação do efeito de k sobre a conectividade do PRM.

As imagens da configuração oficial, com seed 107, N = 100 e k = 5, estão disponíveis em:

- [Mapa gerado](imagens/mapa_seed107.png).
- [PRM construído](imagens/prm_seed107_n100_k5.png).
- [Caminho da BFS](imagens/caminho_bfs_seed107_n100_k5.png).
- [Caminho da DFS](imagens/caminho_dfs_seed107_n100_k5.png).

Os resultados em CSV e os parâmetros em JSON podem ser exportados pela interface. A pasta `resultados/` está reservada para organizar essas exportações locais.

## Roadmap

- Adicionar animações da exploração e do deslocamento e avaliar publicação online.
