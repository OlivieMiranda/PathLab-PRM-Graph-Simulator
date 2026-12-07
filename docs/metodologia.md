# Metodologia do PathLab

## Ambiente e validação

O espaço cartesiano inclui as bordas de 0 a 100 em ambos os eixos. Cada obstáculo é um retângulo de lados paralelos aos eixos. Os retângulos podem se sobrepor e precisam caber inteiramente no ambiente, com S e G em posições livres e distintas.

Para testar um segmento de A até B, use a parametrização `P(α) = A + α(B − A)`, com `0 ≤ α ≤ 1`. Cada faixa do retângulo limita o intervalo de α em que o segmento pode estar dentro do obstáculo. Se os intervalos dos dois eixos se sobrepõem dentro de `[0, 1]`, existe interseção. O encontro em apenas um valor de α já configura contato e conta como colisão.

A validação executa uma busca com fila numa grade de quatro vizinhos com passo de uma unidade. Pontos fracionários conectam-se aos cantos alcançáveis de sua célula. Cada deslocamento da grade também passa pelo teste geométrico do segmento, inclusive quando um obstáculo for mais estreito que uma célula. Um caminho encontrado fornece uma rota livre no modelo de robô pontual. Quando a grade não encontra caminho, uma rota contínua ainda pode existir em passagens que a grade não representa.

Um mapa rejeitado dá lugar ao próximo candidato da mesma sequência pseudoaleatória. A geração desiste após 30 tentativas. A simulação diferencia a falha da validação da falta de uma conexão entre S e G em um PRM de mapa validado.

## Pontos, vértices e vizinhos

O sorteio de obstáculos e a amostragem do roadmap usam instâncias distintas de `random.Random`, inicializadas com a seed selecionada. Alterar N ou k mantém o mapa. Alterar a seed, as posições ou a quantidade de obstáculos invalida o mapa e os resultados associados.

O PRM atribui ID 0 a S, ID 1 a G e IDs consecutivos às amostras a partir de 2. A amostragem rejeita pontos coincidentes com vértices existentes e pontos dentro ou na borda dos obstáculos. Uma amostragem bem-sucedida de N pontos gera N + 2 vértices.

Para cada vértice, calcule as distâncias euclidianas para os demais e ordene os candidatos por distância e depois por ID. Teste os primeiros k, ou todos os candidatos se houver menos de k. Uma colisão descarta a conexão sem examinar um candidato adicional. Cada conexão livre selecionada por pelo menos um extremo vira uma aresta armazenada nos dois sentidos, com o mesmo peso. Assim, o grau pode superar k. A contagem de arestas considera cada par uma vez e o grau médio é `2 × arestas / vértices`.

A implementação calcula distâncias e ordena os candidatos para cada vértice. Para V vértices, essa etapa tem custo de ordem `V² log V`. A abordagem permite acompanhar a construção do roadmap passo a passo e limita a escala prática para N muito grande.

## Busca e métricas

As três buscas usam a mesma instância do grafo, iniciam em S e terminam ao processar G ou esgotar a fronteira. A BFS e a DFS exploram vizinhos em ordem crescente de ID.

- Na **BFS**, um vértice é descoberto quando recebe um predecessor e entra na fila. Ele é visitado quando sai da fila para processamento. Ao parar em G, a fila pode conter vértices descobertos que ficaram fora da ordem de visita.
- Na **DFS**, a pilha guarda o ramo ativo e a posição da exploração de cada vértice. Cada vizinho novo recebe um predecessor e é visitado imediatamente na entrada do seu ramo. Ao esgotar os vizinhos, a busca volta ao vértice anterior na pilha.
- Em **Dijkstra**, a fila de prioridade ordena os candidatos pela distância acumulada e usa o ID em caso de empate. Uma melhora de distância atualiza o predecessor e gera uma nova entrada. A busca descarta entradas desatualizadas e registra o vértice como visitado quando retira sua melhor distância da fila.

O caminho é reconstruído encadeando predecessores de G até S e invertendo a sequência. A distância é a soma dos pesos de suas arestas. Em caso de falha, as contagens de vértices e arestas do caminho são zero e a distância fica ausente. Os tempos usam `time.perf_counter()`. A medição da busca inclui a reconstrução e o cálculo da distância. A medição de construção começa com as amostras já disponíveis e termina com o grafo pronto. A renderização fica fora das duas medições.

Em um mesmo grafo, as três buscas concordam sobre a existência de uma rota e podem retornar caminhos diferentes. A BFS minimiza a quantidade de arestas. Dijkstra minimiza a distância geométrica, que é a soma dos pesos de todas as arestas do caminho. Uma rota com menos arestas pode ter distância geométrica maior se usar conexões longas.

## Experimentos

Uma rodada reutiliza o mesmo mapa validado, S, G, seed e k. O programa sorteia 500 pontos uma vez, usa os primeiros 50, 100, 200 ou 500 pontos para cada cenário e reconstrói o PRM para cada N, pois inserir amostras muda as listas de vizinhos. BFS, DFS e Dijkstra medem o mesmo grafo dentro de cada cenário.

O CSV registra as medidas de cada execução com tempos em milissegundos. O JSON registra os parâmetros e os retângulos do mapa usado. A seed reproduz a configuração espacial e a ordem das buscas para a mesma implementação e os mesmos parâmetros. Os tempos podem variar entre execuções e computadores.

Quando o mapa é editado, a seed continua determinando a amostragem do PRM. Os retângulos exportados no JSON registram a geometria ajustada. Se a validação da grade falhar, o mapa editado continua visível e as buscas e os experimentos aguardam um novo ajuste.
