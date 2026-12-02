# Stepyssey — especificação de jogo (v1)

Decisões do Luis fechadas a 2026-11-29. Este ficheiro é a referência para quem
implementar a seguir. "Stepyssey" substitui o nome de trabalho "Passos pelo Mundo".

- Protótipo publicado: `passos-pelo-mundo/index.html` (GitHub Pages).
- Dados: `passos-pelo-mundo/data/` (cidades, monumentos, travessias, etapas).
- Ferramentas: `passos-pelo-mundo/tools/` (build_places, build_stages, build_gaps).
- Bateria de testes do protótipo: `run.mjs` (Playwright), 222 verificações a passar.

## 1. Identidade

| Item | Decisão |
|---|---|
| Nome do jogo | **Stepyssey** (não foi encontrada nenhuma app com este nome; confirmar na Play Console) |
| Moeda | **Atlas Coins** (AC), duas palavras; sem valor real |
| Ícone | `assets/icon-stepyssey.png` (falta versão quadrada para a Play Store) |
| Idioma no lançamento | Só inglês (o protótipo mantém PT-PT e EN) |
| Concorrente directo | Farwalker: Walk the World (Google Play) |
| O que nos distingue | Passaporte com medalhas por país, coleções, nevoeiro da descoberta, economia de transportes, sem GPS |

## 2. Escala dos passos

Passos reais por km virtual, conforme os km já andados **a pé**:

| Km a pé acumulados | Passos por km |
|---|---|
| 0 a 500 | 400 |
| 500 a 5 000 | 800 |
| mais de 5 000 | 1 400 |

Os km feitos de transporte não contam para estes patamares.

## 3. Passaporte

195 países: 193 membros da ONU mais Vaticano e Palestina. Territórios
(Gronelândia, Hong Kong, Taiwan, etc.) são uma coleção à parte.

## 4. Medalhas por país

| Medalha | Condição |
|---|---|
| Bronze | Chegar ao país, por qualquer meio |
| Prata | 10 km a pé no país |
| Ouro | 100 km a pé no país |
| Diamante | Todos os locais do país visitados a pé |

Países pequenos (rede a pé do país com menos de 200 km): prata aos 10% e ouro
aos 50% dos km da rede do país.

## 5. Atlas Coins: rendimento

| Origem | Atlas Coins |
|---|---|
| Passos | 1 por cada 1 000 passos |
| Cidade nova, a pé | 30 |
| Capital nova, a pé | 100 |
| Monumento novo, a pé | 150 |
| Medalha de prata | 100 |
| Medalha de ouro | 300 |
| Medalha de diamante | 1 000 |
| Saldo inicial | 20 |

**Regra contra abusos:** descobertas e moedas só se ganham a pé. Chegar de
transporte dá a medalha de bronze e mais nada. Sem esta regra, saltar de
autocarro entre cidades rendia mais do que custava.

## 6. Transportes

Duração = distância / velocidade + tempo de embarque.
Preço = km x tarifa, arredondado para cima, mínimo 1 AC.

| Transporte | Velocidade | Embarque | Preço por 100 km | Distância usada | Fase |
|---|---|---|---|---|---|
| Autocarro | 70 km/h | 0 | 5 AC | grafo a pé | 1 |
| Barco | 35 km/h | 30 min | 5 AC | linha recta | 1 |
| Avião | 800 km/h | 45 min | 20 AC | linha recta | 1 |
| Comboio | 120 km/h | 0 | 10 AC | rede ferroviária | 2 |
| Carro | 100 km/h | 0 | 8 AC | grafo a pé (estradas) | 1 |

Regras:
- A espera é em tempo real. Guarda-se a hora de chegada; funciona com a app
  fechada e sem internet.
- Durante a viagem, os passos não dão distância: dão moedas a dobrar
  (2 AC por 1 000 passos).
- Todas as travessias de mar existentes (`travessias.json` sem 5.º elemento)
  passam a ser viagens de barco, pagas e com tempo. Deixam de ser grátis e
  instantâneas.
- As rectas a pé (`g` e `r`) continuam iguais: custam passos.
- Proposta por confirmar: depois de partir, a viagem não se cancela.

Exemplos:

| Viagem | Km | Preço | Duração |
|---|---|---|---|
| Autocarro Lisboa–Porto | 326 | 17 AC | 4 h 39 |
| Barco Lisboa–Funchal | 970 | 49 AC | 28 h 13 |
| Avião Lisboa–Roterdão | 1 850 | 370 AC | 3 h 04 |
| Barco Lisboa–Nova Iorque | 5 400 | 270 AC | 6 dias e 11 h |
| Avião Lisboa–Nova Iorque | 5 400 | 1 080 AC | 7 h 30 |

### Calibração (escolha do Luis: bilhetes baratos)

Alvo: um voo Lisboa–Roterdão custa cerca de 2 semanas de caminhada a 10 000
passos por dia, com descobertas normais.

Contas: nas rotas directas há uma cidade nova a cada 25 km, em média (medido no
grafo). Na fase intermédia, 10 000 passos são 12,5 km, ou seja 10 AC de passos
mais 15 AC de cidades, cerca de 25 AC por dia. 370 / 25 = 15 dias.
Monumentos e medalhas são um extra para quem explora mais.

Se os valores mudarem, manter este alvo.

## 7. Rede de transportes (propostas técnicas, ajustáveis)

- **Aeroportos:** base OurAirports (domínio público). Entram os `large_airport`
  e os `medium_airport` com serviço regular. Cada aeroporto liga-se ao nó de
  cidade mais próximo (até 40 km) por uma recta a pé. Há voo entre dois
  aeroportos se pelo menos um for grande, ou se forem ambos médios e estiverem
  a menos de 1 500 km. Não há horários reais.
- **Barcos:** os links de mar que já existem. Portos adicionais ficam para depois.
- **Autocarros:** entre cidades com 50 000 habitantes ou mais (ou capitais), na
  mesma rede terrestre, até 800 km pelo grafo. Na fase 1 a estação é o centro
  da cidade; a posição real das estações (OpenStreetMap) fica para depois.
- **Comboios:** rede própria feita com o OpenStreetMap (`tools/build_rail.py`,
  workflow `build-rail.yml`). Linhas `railway=rail` sem pátios nem desvios; a
  estação de cada cidade grande é a mais próxima do centro (até 6 km); as
  ligações são entre estações vizinhas ao longo da linha (até 700 km) e no jogo
  somam-se até 2 000 km. Dados em `data/trens.json` e, com o desenho real das linhas, `data/trens_linhas.json` (só se carrega ao comprar bilhete). O autocarro e o comboio andam pelo percurso real no mapa (estradas das etapas e linhas do OSM). Preço 10 AC por 100 km,
  120 km/h. Sem `trens.json` o separador mostra que a rede ainda não existe.

## 7b. Ícones no mapa

Aeroportos (zoom 6,5 os grandes, 8,5 os médios), estações de comboios (8,5),
portos (8) e paragens de autocarro (11,5, no centro da cidade) aparecem como
ícones redondos coloridos. Tocar abre uma janela: se o jogador está na cidade
(ou a menos de 8 km do porto), "Ver ligações" abre os bilhetes desse transporte;
senão mostra a distância e oferece ir a pé até à cidade. Cada tipo pode
desligar-se nas Definições (Mostrar no mapa).

## 7c. Arte

Ícones feitos no ChatGPT (folha 4x3) cortados para `assets/`: `v-*.png` (veículos vistos de cima, viram-se
para onde vão durante a viagem), `b-*.png` (círculos dos aeroportos, estações, portos e paragens) e
`coin.png` (Atlas Coin, ao lado do saldo). Para trocar um, substituir o PNG com o mesmo nome. O comboio
(`v-train.png`) é provisório.

## 8. Tutorial (obrigatório)

Tem de explicar: a escala em 3 fases, as Atlas Coins, os transportes e a espera
em tempo real, as medalhas, e as rectas a pé nas zonas sem estrada.

## 8b. Notas da implementação da fase 1

- Aeroporto → a maior cidade-estação a menos de 25 km (senão a mais próxima até 40 km). Voo mínimo: 200 km.
- Para usar um transporte o viajante tem de estar a menos de 6 km do centro da cidade (8 km no caso do porto).
- Medalhas de prata/ouro em países pequenos: mínimos de 1 km e 4 km, limitados a 10 e 100 km.
- O planeador a pé deixou de atravessar o mar; só os barcos usam os links de mar.
- Comprar bilhete a meio de uma viagem a pé abandona essa viagem (o caminho já feito fica).
- Não há cancelamento depois de partir.
- Parâmetros de teste no URL: `?notut` (salta o tutorial) e `?scale=0.3` (multiplicador de escala).
- Exemplos medidos: autocarro Lisboa–Porto 327 km = 17 AC (4 h 41); barco Lisboa–Funchal 972 km = 49 AC; avião Lisboa–Roterdão 1 807 km = 362 AC (3 h 01); avião Lisboa–Madrid 503 km = 101 AC.

## 8e. Dados reais dos comboios (2026-11-29)

- `data/trens.json`: 6 410 estações e 17 726 ligações; `data/trens_linhas.json`: 13 MB de desenhos.
  Gerados com `build-rail.yml` (esqueletos por grupo de países) e `build-rail-juntar.yml` (junta os
  esqueletos de uma execução anterior, indicando o número da execução).
- A primeira junção deu 219 mil ligações e 674 MB (linhas paralelas contornavam as estações). Agora a
  pesquisa pára ao entrar a menos de 1,5 km de outra estação escolhida, cada estação guarda as 8
  ligações mais curtas e os desenhos têm pontos a 800 m (sobe sozinho se passar de 25 MB).
- Os 38 grupos entraram (incluindo Índia, Coreias e Taiwan). Exemplos com dados reais: Lisboa→Porto 352 km; Tóquio→Chiba 49 km; Seul→Busan 426 km; Deli tem 756 destinos de comboio.
- Para refazer: `build-rail.yml` (todos) ou `build-rail-extra.yml` (Índia e Coreias) e depois `build-rail-juntar.yml` com os números das execuções.

## 8c. Portos reais nos barcos

- `data/travessias.json` guarda os pares de cidades (coordenadas do centro). O script
  `tools/build_ports.py` (workflow `build-ports.yml`, manual) procura no OpenStreetMap, num raio de
  12 km de cada cidade, o terminal de ferry mais próximo (`amenity=ferry_terminal`) e, se não houver,
  o porto (`harbour=yes`, `seamark:type=harbour`, `industrial=port`). Resultado: `data/portos.json`
  `{"v":1,"ports":{"lon,lat da cidade":[lon,lat,"nome"]}}`.
- O jogo usa essas coordenadas para o ícone do barco e para a viagem (parte e chega ao porto, junto à
  água). A cidade (nome, país) continua a ser procurada pelo centro. Sem porto no ficheiro, mantém-se o
  centro da cidade. O ícone do barco nos portos é estático (não anima).
- Raio de utilização do porto: 14 km (`NETC.portM`), para quem está no centro de uma cidade grande.
- Resultado da 1.ª passagem (raio 12 km): 691 portos em 1 176 cidades (Lisboa → Terminal Fluvial do
  Terreiro do Paço; Funchal → porto do Funchal). As restantes são sobretudo ligações por terra/rio
  sem terminal no OpenStreetMap e ficam no centro da cidade. Das 578 cidades das ligações de barco,
  76 ficaram sem porto (ex.: Los Angeles, Sassari, Port Sudan), muitas porque o porto fica a mais de 12 km.
- 2.ª passagem (`build-ports-extra.yml`, `build_ports.py completar`): só essas 76 cidades, raio 35 km.
  Acrescenta ao `portos.json`; o que continuar sem porto fica no centro da cidade.
- Resultado final: 740 portos no ficheiro; das 578 cidades de barco só 27 ficaram sem porto (sobretudo
  portos de rio no Congo, Amazónia e Sibéria, mais Port Sudan, Pemba, Labasa, Bandar Lampung e Grytviken).
  Los Angeles ficou com o terminal de Marina del Rey (~20 km do centro) e Sassari com o cais de Porto Torres.

## 8f. Onde se parte e onde se chega

- Só se embarca de avião ou comboio no próprio aeroporto ou estação (até 6 km). Longe deles, a janela mostra o mais perto e o botão "Ir a pé até lá" leva a pé ao aeroporto/estação (lugar virtual `stop:...`). Ex.: do Mónaco ao aeroporto de Nice, 19 km.
- Avião: parte do aeroporto e chega ao aeroporto (não ao centro da cidade). Cada cidade usa o seu
  aeroporto principal: o grande (L) e, entre iguais, o mais perto do centro. A distância e o preço
  contam de aeroporto a aeroporto.
- Comboio: parte e chega à estação (coordenadas da estação escolhida da cidade). Barco: ao porto (8c).
- Autocarro e carro: centro da cidade (paragens reais do OpenStreetMap ficam para depois).
- Quem está no aeroporto ou na estação (até 6 km) conta como estando nessa cidade, mesmo que o
  centro fique mais longe (ex.: aeroporto de Lisboa a ~7 km). Ao chegar, o viajante fica no aeroporto.

## 8d. Territórios remotos

- Verificação (2026-11-29): todas as massas de terra com cidades têm aeroporto ou porto, exceto 4
  territórios. Port Stanley (Malvinas) tem aeroporto a 43 km: `NETC.airLinkM` passou a 50 km.
- Sem aeroporto nem porto regular, ligam-se com barcos de abastecimento/expedição reais, definidos em
  `tools/add_remote_links.py` (acrescenta a `data/travessias.json`): Papeete↔Adamstown (Pitcairn),
  Saint-Denis (Reunião)↔Port-aux-Français (Kerguelen), Port Stanley↔Grytviken (Geórgia do Sul).
- As cidades de ilhas fora do grafo a pé (Porto Rico, Reunião, Martinica, etc.) passam a ter também
  ligações de barco (antes eram ignoradas por não terem nó no grafo).

## 9a. Diário por dias e missões

- Estado `S.days["AAAA-MM-DD"]` (data local): `st` passos, `wm` metros a pé no mapa, `rm` metros em
  transporte, `co` moedas, `pl` locais descobertos, `cn` países novos, `p` percurso a pé (pontos com
  mínimo de 200 m entre eles, máximo 800; dias passados ficam em texto compacto, polyline 5), `rd`
  viagens do dia (modo, origem, destino, km, desenho a 1 km). Antes desta funcionalidade não há histórico.
- Diário (separador): em cima as missões, depois as estatísticas, os dias (hoje aberto, cada dia com
  km a pé, km em transporte, moedas, locais, países, desenho do percurso e descobertas desse dia),
  as viagens e as descobertas.
- Missões (a semana vai de segunda a domingo): gráfico de passos por dia com a linha dos 6 000;
  (1) 6 000 passos hoje: +5 AC; (2) km a pé na semana: +25 AC, alvo = 42 000 passos na fase atual,
  arredondado a 5 km e fixo durante a semana (`S.miss.t`); (3) 6 000 passos em 4 dias da semana: +15 AC.
  Pagamento automático, uma vez (`S.miss.c`), com aviso. Os passos dados em transporte contam para os
  passos mas não para os km a pé.
- Estatísticas: melhor dia, média dos últimos 7 dias, dias seguidos com o objetivo e dias com passos.
- Cartão "Pelo caminho" (botão de localização nos botões do mapa): ver 9b.

## 9b. Pelo caminho (Wikipédia)

- Ao tocar no botão, o jogo pede à Wikipédia (no idioma do jogo) os artigos a 10 km da posição
  (`list=geosearch`, até 30) e depois o resumo do artigo escolhido (`/api/rest_v1/page/summary`), que
  traz o texto curto e o endereço da foto (Wikimedia). Nada é guardado no jogo: sem internet mostra
  um aviso. O telemóvel guarda as fotos na cache normal do navegador.
- O cartão mostra foto, título, descrição, distância, o início do texto (cortado a ~420 caracteres),
  "Ler na Wikipédia" (abre o artigo noutro separador), "Outro lugar" e o crédito: texto CC BY-SA 4.0 e
  foto com o autor indicado no artigo. Começa por um dos 6 mais próximos.
- Um pedido por abertura, mais um por cada lugar novo (os já vistos ficam em memória até fechar o jogo).

## 9. Pendente

- Afinar a tabela de valores com o Luis depois de jogar o protótipo.
- Alojamento dos dados (73 MB e a crescer): proposta Cloudflare R2, precisa do aval do Luis.
- App Android com passos reais (Health Connect): só com ordem explícita.
- Confirmar "Stepyssey" na Play Console e preparar o ícone quadrado.

## 10. Regras de trabalho com o Luis

- Responder em português de Portugal, com explicações simples.
- Decisões: opções com prós e contras e uma recomendação; quem decide é ele.
- Sem subagentes, salvo ordem dele. Sem lembretes recorrentes.
- A bateria de testes deste protótipo está autorizada. Builds APK/AAB e a
  bateria do Ashenstride nunca correm sem autorização explícita.
- Implementação: Sonnet 5.5 high.

## 8g. Cor do selo do passaporte

- O selo de cada país toma a cor da medalha mais alta: bronze (castanho acobreado), prata (cinzento prateado), ouro (dourado) e diamante (azul-gelo), com fundo e brilho da mesma cor. As quatro bolinhas de medalha por baixo mantêm-se. Antes a cor era aleatória por país.

## 8h. Filtros dos transportes no mapa

- Botão na coluna lateral do mapa (por baixo do pino "Pelo caminho"): abre um painel com Aeroportos, Comboios, Portos e Autocarros. Fica com um ponto amarelo quando algum está escondido. Saiu das Definições.

## 8i. Capitais de distrito (fase 1)

- `tools/build_admin.py` (workflow `build-admin.yml`, manual) marca no `data/cidades.json` a capital de cada distrito, província ou região (GeoNames `PPLA`) com um 9.º campo `1`, e acrescenta as que têm menos de 15 000 habitantes. Resultado: 3 476 capitais de distrito em 216 países (Portugal: 18 distritos mais Funchal e Ponta Delgada; Lisboa já é capital do país). Depois de correr `build_places.py` é preciso correr este script outra vez.
- No jogo: a capital de distrito aparece no mapa a partir do zoom 7,5 (antes, uma cidade de 35 000 habitantes só aparecia aos 9,5) e conta como ponto de autocarro (`isHub`), por isso todos os distritos têm pelo menos uma paragem. As estações de comboio de cada distrito ficam para a fase 2 (país a país).

## 8j. Comboios em todas as cidades de 15 000 habitantes ou mais (fase 2, opção B)

- `build_rail.py juntar` escolhe agora a estação de **todas** as cidades do ficheiro (`HAB_MIN` 15 000 habitantes, capitais e capitais de distrito) e não só das de 50 000. Resultado: 14 335 estações (antes 6 410), 30 646 ligações, `trens.json` 1 MB, `trens_linhas.json` 14 MB (o limite continua a ser 25 MB e os desenhos mantêm-se a 800 m).
- No jogo: as cidades pequenas com estação a menos de 6 km entram como "hubs só de comboio" (`railOnly`): têm comboio mas não têm autocarro nem avião (`airportHub` ignora-as). Um bairro de uma cidade grande (a menos de 5 km de uma cidade maior) não conta como cidade de comboio. O `railReach` usa uma fila binária (a rede é agora 2 vezes maior).
- Os dados de apoio (esqueletos das linhas) ficam no GitHub 3 dias, até 2 de dezembro; para refazer depois é preciso voltar a correr `build-rail.yml` e `build-rail-extra.yml`.

## 8k. Monumentos extra, aeroportos da Ucrânia e ilhas (fase 3)

- `tools/build_monuments_extra.py` (workflow `build-monuments-extra.yml`, manual) pede ao Wikidata, país a país, muitos mais monumentos: 24 classes (castelos, igrejas, museus, parques nacionais, cascatas, vulcões, estádios, jardins, teatros…) mais património UNESCO, com mais resultados nos países grandes (`parametros`). `juntar` nunca retira os existentes, dá país ao monumento sem país (cidade mais próxima, até 60 km; isto resolve os Países Baixos) e limita por cidade: capital ou mais de 1 M 30, mais de 300 mil 15, mais de 100 mil 8, resto 4 (UNESCO e muito conhecidos ficam sempre).
- Mais monumentos tornam a medalha de diamante (descobrir tudo no país) mais difícil.
- `data/aeroportos.json` passou a incluir os principais da Ucrânia (Kiev Boryspil e Zhuliany, Lviv, Odessa, Kharkiv, Dnipro), acrescentados em `EXTRAS` de `build_transport.py`. A Palestina continua sem aeroporto.
- Rede a pé das 15 ilhas que faltavam (KI MH FM NR PW TV ST no Geofabrik; AG BB DM GD KN LC VC TT sem extrato, por isso vão ao Overpass por caixa geográfica, passo "Descarregar ruas das ilhas sem extrato" do `build-stages.yml`). Grupos novos: `ilhas-pacifico-stp` e `caraibas-leste`. Depois de correr, `python3 tools/build_transport.py --so-paises` atualiza `paises.json`.

## 8l. Onde estás (descrição do lugar) e fim do "Pelo caminho" no mapa

- O botão "Pelo caminho" saiu da coluna lateral do mapa (a função `openNearby` mantém-se para testes). No lugar dele, o cartão de chegada (a pé ou de transporte) e o cartão "Já estás aqui" de uma cidade ou monumento mostram a foto e uma descrição curta da Wikipédia desse lugar (`hereBox`/`hereFill`).
- O artigo é escolhido por proximidade das coordenadas (10 km para cidades, 2 km para monumentos) e nome igual; se não houver, pesquisa pelo nome e país. Sem internet ou sem artigo, o cartão fica como antes. Nada fica guardado no jogo; só há pedidos quando o cartão abre.

## 8m. Travessias de barco curtas contam como etapa a pé

- `build_stages.py` tem `FERRY_MAX_KM` (entrada `barco_max_km` do workflow, 0 por omissão): uma ligação que só existe com barco passa a ser etapa a pé se o barco tiver até esse valor (6 km sugeridos: rios e baías). Resolve casos como Dordrecht–Papendrecht, em que a falta da ligação obrigava a uma volta de 100 km por Gouda. As ligações com `barco` já falhadas são recalculadas quando `barco_max_km` > 0.

## 8n. Monumentos por caixa de coordenadas

- A pergunta por país não serve para territórios cujos lugares no Wikidata têm o país da metrópole (Guadalupe, Macau, Reunião…) nem funcionou para os Países Baixos. `build_monuments_extra.py caixa` (workflow `build-monuments-caixa.yml`) pesquisa por caixa à volta das cidades do país e só guarda o que fica mais perto de uma cidade desse país. Resultado: 21 385 monumentos; só a Ilha do Natal (CX) e as Terras Austrais (TF) ficam sem monumentos.
- Depois de cada corrida de `build-stages.yml` refaz-se `data/paises.json` com `python3 tools/build_transport.py --so-paises` (km da rede a pé por país).

## 8o. Carimbos ilustrados do passaporte

- Os 195 países têm um carimbo ilustrado em `data/selos/<CC>.webp` (360 px de largura, fundo transparente, uma cor de tinta por país). Foram gerados no ChatGPT em folhas de 10 (texto em inglês fixo: nome do país em maiúsculas e o monumento) e recortados com `cut.py` (componentes ligados + transparência por luminância). A lista `SELOS` no `index.html` diz quais usam imagem; os restantes caem no carimbo desenhado em CSS.
- No passaporte e no efeito de carimbo o selo aparece com a data por baixo, os quatro pontos de medalha e um brilho à volta na cor da medalha mais alta (bronze, prata, ouro, diamante; classes `t-b/t-s/t-g/t-d` com `--halo`).
- Peso total ~14 MB; as imagens só são pedidas para países já visitados (`loading="lazy"`). Antes da Play Store, mover para o armazenamento externo com o resto dos dados.


## 9. Roteiro das ideias do ChatGPT (ordem acordada em 2026-11-30)

Estado: os pontos 1 a 8 estao feitos (2026-11-30); os restantes aguardam, um de cada vez, quando o Luis disser.

1. **Menu inferior com 5 botoes** (Mapa, Passaporte, Explorar, Coleções, Perfil). FEITO. Explorar = missoes e estatisticas de objetivos; Perfil = totais, diario (dias, viagens, descobertas) e botao para Definicoes (a engrenagem do topo continua).
2. **Pagina do pais e novo diamante**: FEITO (ver 9.1). diamante = medalhas anteriores + todos os locais de uma lista fixa curada por pais (5 a 15, alcancaveis a pe; cuidado com ilhas e paises pequenos). Novos locais no futuro nao retiram diamantes ja ganhos.
3. **XP, niveis (1 a 100) e cartao de descoberta**: FEITO (ver 9.2). ponto central onde cada descoberta alimenta XP, conquistas, postais e medalhas. Niveis nao bloqueiam paises nem transportes. Valores de XP por balancear com simulacao.
4. **Album de bilhetes**: FEITO (ver 9.3). gerado a partir das viagens ja registadas (origem, destino, transporte, distancia, custo, data); um estilo por transporte; partilha como imagem.
5. **Conquistas**: FEITO (ver 9.4). (comecar com cerca de 40, crescer ate ~150): caminhada, exploracao, transportes, colecionismo.
6. **Capas e identificacao do passaporte**: FEITO (ver 9.5). (capas desbloqueaveis por AC ou conquistas).
7. **Postais**: FEITO (ver 9.6; a regra mudou: fotos da Wikimedia Commons com atribuicao). (pelo menos um por pais; ilustracoes proprias, nunca fotos de terceiros).
8. **Souvenirs e lojas**: FEITO (ver 9.7). (sumidouro de Atlas Coins; arte propria; precos a balancear).

Fora de ambito por agora: expedicoes e eventos temporarios. Antes da Play Store: mover dados pesados (selos, postais) para armazenamento externo e prever copia de seguranca do progresso.

### 9.1 Pagina do pais e selecao nacional (ponto 2, feito em 2026-11-30)

- **Diamante novo**: bronze + prata + ouro + todos os locais da selecao nacional do pais. Ja nao exige todos os pontos do pais. `checkDiamond` corre ao descobrir um local e ao ganhar prata/ouro.
- **Selecao nacional**: `data/selecao.json` (`{v, s:{CC:[ids]}}`, ids `g<geonames>` e `w<wikidata>`), gerada por `tools/build_selecao.py`. 5 a 15 locais por pais (raiz do numero de pontos; menos se o pais tiver menos): capital sempre, metade cidades (as maiores, a mais de 25 km umas das outras, ligadas a rede a pe), metade monumentos (os mais conhecidos, a menos de 15 km de uma cidade ligada; 2 km para vulcoes, parques e cascatas; no maximo 1 estadio e 2 por cidade). O ficheiro fica congelado: correr o script sem `--refazer` nunca altera paises ja presentes. Antes do lancamento ainda se pode refazer (por exemplo quando as redes das ilhas chegarem).
- Pontos do mundo que coincidem com pontos escritos a mao (Lisboa, Torre de Belem...) sao resolvidos por `ALIAS` em `addWorld`.
- **Ficha do pais**: `data/paises_info.json` (`{v, i:{CC:[continente, capital, area km2, [linguas ISO 639-3], [moedas ISO 4217]]}}`), tirada de mledoze/countries (ODbL). Nomes de linguas e moedas vem de `Intl.DisplayNames`. Sem populacao por agora.
- **Pagina do pais** (`openCountry(cc, tab)`): cabecalho com bandeira, continente e capital; separador Geral (percentagem explorada, cidades, monumentos, quatro medalhas, lingua, moeda, area) e separador Locais (selecao nacional com os descobertos marcados e os nomes visiveis para planear; tocar leva ao local no mapa; outros locais descobertos). Abre tambem para paises por visitar (as casas vazias do passaporte sao botoes). O separador Colecao (postais, souvenirs) entra com os pontos 7 e 8.

### 9.2 Experiencia, niveis e cartao de descoberta (ponto 3, feito em 2026-11-30)

- **Escolhas do Luis**: curva B e opcao 2 (explorar vale mais do que so andar), depois de uma simulacao: 10 000 passos/dia dao cerca de 260 a 300 XP/dia; nivel 20 em 3 meses, 50 em ano e meio, 100 em 6 anos e meio.
- **Curva** (`XPV`, `xpFor`, `levelOf`): nivel n pede 60 x (n-1)^2 XP; maximo 100 (588 060 XP).
- **Ganhos**: 10 XP por 1 000 passos (fracao guardada em `S.xpF`); cidade 100; capital 400; monumento 150; pais novo 1 000 (o de partida nao conta); continente novo +1 000 (o de partida nao conta; `S.conts`); prata 300; ouro 1 000; diamante 3 000; missao do dia 25; km da semana 100; dias da semana 60.
- **Titulos** (`TITLES`): Turista 1, Viajante 5, Aventureiro 10, Explorador 20, Globetrotter 35, Mestre Explorador 50, Embaixador Mundial 75, Lenda do Atlas 100.
- Os niveis nao bloqueiam nada e nao dao Atlas Coins (a economia ja tem moedas a mais); recompensas de nivel (capas, titulos) ficam para o ponto 6.
- Subir de nivel: aviso e entrada `level` no diario. Jogos gravados antes disto recebem XP retroativo (`retroXp`: passos + diario).
- **Perfil**: cartao no topo com titulo, nivel, barra e XP em falta.
- **Cartao de descoberta** (`discFx`, `#discfx`): para monumentos, capitais e locais da selecao nacional; mostra nome, pais, +AC, +XP e o progresso da selecao; nao bloqueia o mapa, some ao fim de 4,5 s (fila ate 4) e tocar abre o lugar. Cidades comuns continuam com aviso simples, agora com XP.

### 9.3 Album de bilhetes (ponto 4, feito em 2026-11-30)

- Fica em Coleções, no separador **Bilhetes** (ao lado de **Locais**). Um bilhete por viagem de transporte completa (`S.trips` com `mode`: avião, comboio, barco, autocarro, carro). Viagens a pé não geram bilhete.
- Arte: 5 imagens feitas no ChatGPT (`assets/bilhetes/plane|train|boat|bus|car.webp`, 960x640, ~60-85 KB cada). Sem texto desenhado; o jogo escreve por cima. Zonas de texto em `TK` (pixéis da imagem original 1536x1024): zona principal (De, Para, km, custo) e talão (transporte, km, data, N.º).
- Mostra resumo (n.º de bilhetes, km, contagem por transporte) e os bilhetes do mais recente para o mais antigo; N.º = ordem da viagem (0001...).
- **Partilhar**: `ticketCanvas` desenha o bilhete a 1536x1024 num canvas e `shareTicket` usa Web Share com ficheiro (telemóvel) ou descarrega PNG. O canvas só pode ser exportado com a imagem do mesmo domínio (GitHub Pages/app); em `file://` o browser bloqueia (mostra aviso). Os testes T39 correm por http local.
- Os bilhetes não dão XP nem AC. Ideia futura: conquistas por n.º de bilhetes (ponto 5).

### 9.4 Conquistas (ponto 5, feito em 2026-11-30)

- 52 conquistas em 23 famílias (`ACH_F`), 6 categorias (Coleção: postais 10/50/200 e souvenirs 5/15/30, acrescentadas com os pontos 7 e 8): Caminhada (passos, km a pé, dias com meta), Exploração (países, cidades, capitais, monumentos, 6 continentes pisados, continente completo x6), Medalhas (ouro, diamante), Transportes (bilhetes, os 5 transportes, km de transporte), Carreira (nível, missões).
- Escalões por família (I, II, III...) com recompensa crescente: AC 50/150/400/1000/2500/10000 e XP 100/300/800/2000/5000/20000. Conquistas de nível não dão XP (evita ciclo). Continente completo: 2000 AC, 5000 XP e a capa desse continente (`S.covers`, usada no ponto 6).
- Os 195 países repartem-se por 6 continentes (`cont6`): `paises_info.json` dá Europe/Africa/Asia/Oceania/Americas e a lista `SA_CC` separa a América do Sul (12 países) da do Norte.
- `checkAch()` corre em cada gravação (`saveNow`), compara `achMetrics()` com as metas e grava `S.ach[id] = data`. Até 3 conquistas: um aviso por cada; mais de 3: um só aviso resumo. Jogos antigos recebem tudo o que já cumpriram na primeira gravação.
- Capitais/cidades só contam com os dados do mundo carregados; continentes só com `paises_info.json`.
- Ecrã: Perfil > botão Conquistas (contagem e barra) > lista com emblema, descrição, progresso e recompensa. Emblemas do ChatGPT em `assets/conquistas/*.webp` (25 ícones 160 px, ~230 KB no total; 4 de reserva: postcard, shop, passport, chest).

### 9.5 Capas e identificação do passaporte (ponto 6, feito em 2026-11-30)

- Topo do Passaporte: capa atual (com "STEPYSSEY" e "PASSAPORTE" escritos por cima), nome do explorador, título, nível, data do primeiro país, contagem de países e linha MRZ com o nome.
- **Personalizar** (botão ou toque na capa): nome (máx. 24 caracteres, `S.name`) e escolha da capa (`S.cover`).
- 11 capas (`COVERS`, `assets/capas/*.webp`, 400x600, arte do ChatGPT): 5 de oferta (navy Clássica, burgundy Caminhante, green Trilhos, black Noturna, sand Expedição) e 6 de continente (eu, af, as, na, sa, oc), ganhas com a conquista "continente completo" (`S.covers`). As bloqueadas mostram "x de y países".
- Ideia futura: capas compradas com AC ou dadas por níveis.

### 9.6 Postais (ponto 7, feito em 2026-11-30)

- Decisão do Luis: molduras desenhadas no ChatGPT (5, `assets/postais/`) + fotos reais da Wikimedia Commons. Licenças aceites: CC0, domínio público, CC BY, CC BY-SA (nunca NC/ND). O autor e a licença aparecem no verso, com ligação à página do ficheiro.
- Dados: `tools/build_postais.py` (workflow "Gerar postais") gera `data/postais.json` = `{id: [ficheiro, autor, licença, raridade 0-4]}`. Candidatos: seleções nacionais, capitais, 5 maiores cidades por país, UNESCO e os 20 monumentos mais famosos por país; só fotos deitadas com 900 px ou mais. Resultado de 2026-11-30: 4019 postais (3138 monumentos, 881 cidades), 342 KB. 1393 ficaram de fora por terem a foto em pé.
- O jogo não guarda imagens: pede-as a `commons.wikimedia.org/wiki/Special:FilePath/<ficheiro>?width=330|960`.
- Ganha-se o postal ao descobrir o lugar (`grantPostcard` em `discoverPoi`); quem já o tinha descoberto recebe-o com a data original (`syncPostcards`). `S.pc[id] = data`.
- Raridade pelo nº de edições da Wikipédia (percentis): Lendário 3% (moldura art déco), Épico 9% (selo), Raro 20% (vintage), Incomum 30% (aéreo), Comum (polaroid).
- Ecrã: Coleções > Postais (grelha, até 80 mais recentes); toque abre a frente grande e o verso.
- Por fazer: postais em pé (moldura vertical), partilhar postal como imagem, verificação legal antes da Play Store.

### 9.7 Souvenirs e lojas (ponto 8, feito em 2026-11-30)

- 30 souvenirs (`SOUV`), um por país, arte do ChatGPT em `assets/souvenirs/*.webp` (220 px, fundo transparente). Cada um só se compra no seu país (`S.pos.country`), uma vez, com Atlas Coins. `S.sv[id] = data`; fica no diário (`souv`).
- Preços (`SV_PRICE`): 250 (países fáceis de alcançar a partir da Europa), 500, 1000 (destinos distantes). Total da coleção: 17 250 AC, fora os bilhetes para lá chegar.
- Conta que justifica os preços: um jogador de 10 000 passos/dia ganha cerca de 10 AC dos passos, ~11 AC/dia de missões e, pelas descobertas (cidade 30, capital 100, monumento 150), cerca de 250 AC/dia na fase rápida (25 km/dia) e 80 a 120 AC/dia nas fases seguintes. Um souvenir comum custa 1 a 3 dias de jogo, um raro 4 a 12; os bilhetes de avião continuam a ser a maior despesa. A rever com dados reais de jogo.
- Loja: cartão "Loja de souvenirs" no topo de Explorar e de Coleções > Souvenirs quando o país atual tem um souvenir por comprar; aviso ao entrar no país. Prateleira em Coleções > Souvenirs (comprados primeiro, depois o do país atual).

### 9.8 Acrescentos de 2026-12-01

- **Postais em pé**: as fotos verticais passam a dar postal, com 5 molduras verticais 2:3 do ChatGPT (`assets/postais/*-v.webp`, zonas em `PC_FRV`). `postais.json` leva um 5.º valor `1` nas fotos em pé. Regra de tamanho: 900 px ou mais no lado maior e 600 no menor. Total: 4616 postais (613 em pé), 404 KB.
- **Souvenirs**: 60 (mais 30 países), com um 4.º escalão de preço de 2000 AC para os destinos mais remotos (Madagáscar, Mongólia, Papua-Nova Guiné). Coleção completa: 42 000 AC. Conquista "Mala cheia" ganha o escalão IV (60 souvenirs); total de conquistas: 53.
- Decisões do Luis: a lista da seleção nacional continua a mostrar os nomes por descobrir; os selos ficam com o brilho (sem fundo colorido).
- **Souvenirs, opção 2 (2026-12-01)**: 225 souvenirs. Cada um dos 195 países tem pelo menos um; os 30 países mais visitados têm dois. Preços: 15 a 250 AC, 60 a 500, 123 a 1000, 27 a 2000; coleção completa: 210 750 AC. A loja mostra todos os artigos do país atual e o aviso de entrada lista-os. "Mala cheia" tem 6 escalões (5, 15, 30, 60, 120, 225); total de conquistas: 55.
- Recorte da arte: `recorta.py` (fora do repositório, em /home/claude/arte) recorta cada objeto pelo contorno real, nunca por quadrados fixos, porque os objetos largos passavam para a célula do lado e ficavam cortados. Os originais das folhas estão em Downloads/stepyssey-arte no PC do Luis (sv1-4, stp-sv5-8, stp3-01 a 19).

### 9.9 Perfil novo (2026-12-01)
- Perfil = quem és: cartão do viajante (inicial do nome por agora, avatar ilustrado no passo seguinte; nome, título, nível, desde quando, local atual, barra de XP, botao Personalizar viajante, roda dentada para Definições), cartão do passaporte (capa equipada, N/195, medalhas bronze/prata/ouro/diamante), conquistas (4 favoritas, escolhidas com a estrela na lista de conquistas; as que faltam preenchem-se com as mais recentes), 6 estatisticas de sempre e menu: Diario de exploracao, Estatisticas detalhadas, Titulos de explorador, Definicoes.
- Diario, estatisticas detalhadas e titulos sao subpaginas (separador Perfil continua marcado). Estado novo: `S.fav` (ate 4 ids).
- Avatares (24, `assets/avatares/`, 256 px): a01-a12 de oferta; b01-b06 por nivel (10, 20, 35, 50, 75, 100); b07-b12 por continente completo (Europa, Africa, Asia, America do Norte, America do Sul, Oceania, o mesmo que as capas). Escolhem-se em Personalizar viajante; `S.avatar`. Sem avatar escolhido, o cartao mostra a inicial do nome.
- Por fazer: avatar na primeira pagina do passaporte, titulos a escolha, esconder botoes de teste (+100 passos, multiplicador) na versao final.

## 9.10 Conquistas, capas e partilha de postais (2026-12-01)
- 144 conquistas em 35 famílias (até 6 metas cada), 6 categorias; 12 ícones novos.
- 17 capas; 6 novas desbloqueadas por conquistas (Avião/Comboio/Barco III, Épicos III, Ouro III, Diamante III).
- Postais: botão "Partilhar postal" gera imagem com faixa de atribuição (miniatura da API da Commons, CORS).
- Autocarros reais: `data/autocarros.json` = `{"v":1,"s":{idDaCidade:[lon,lat,nome]}}` (estação de autocarros OSM, `amenity=bus_station`, a mais próxima do centro, até 5 km), gerado por `tools/build_bus.py`. Os pedidos ao OSM correm no workflow `build-bus-op.yml` (`tools/bus_overpass.py`: Overpass por quadrículas de 3 graus onde há cidades com paragem); o `build-bus.yml` (Geofabrik) é muito lento nos países grandes e o Overpass público falhou (502). Os dados atuais vêm do `build-bus-wd.yml`: estações OSM já obtidas (8 grupos) + Wikidata; cobre cerca de 3300 cidades, as outras ficam no centro da cidade.
- No jogo (`BUSST`): com estação conhecida, o autocarro embarca e chega à estação (como o comboio): `hubPt(h,'bus')`, `hubDist` e marcador do mapa usam a estação e o nome dela; longe da estação indica "ir a pé até ao terminal". Sem estação (ou fora da rede de estradas) mantém o centro da cidade. O carro continua a sair do centro.

## 9.11 Postais ilustrados (lugares sem foto)
- `pcE(id)`: devolve a entrada da Commons ou, sem foto, `['@c|m-<continente>', 'Stepyssey', 'Ilustração', 0]` (raridade comum). 12 ilustrações em `assets/postais/ilu/` (c = cidade, m = monumento/natureza; eu, af, as, na, sa, oc), feitas no ChatGPT (cenas genéricas, sem monumentos reais).
- Verso e partilha mostram "Ilustração: Stepyssey" (sem ligação à Commons).
- Possível melhoria futura: mais variantes por continente para haver menos repetição.

## 9.12 Expedições
- Menu: secção "Expedições" no separador Explorar (cartões; toque abre o detalhe com mapa, carimbos, pontos de interesse e postais). Código: bloco EXPEDIÇÕES em index.html (`expStart`, `expAdd`, `expFinish`, `expLock`, `expOpenDetail`).
- Regras: uma expedição ativa de cada vez; sair a meio (abandonar ou começar outra, com confirmação) faz recomeçar do zero. Só contam passos a pé (não os de transporte); metros = passos x passada x escala. Os passos contam também para o descobrimento normal.
- Cadeias (`cadeia`, `parte`): a parte 1 está aberta; a parte 2 pede a 1; a parte 3 em diante pede a anterior e ter concluído a parte 1 de outra cadeia.
- Níveis: 1 fácil (30 a 50 km), 2 média (~100 km), 3 difícil (até 150 km).
- Recompensas: carimbo por etapa (SVG desenhado), postal exclusivo por etapa (ids `x:<exp>:<n>`), postal lendário de conclusão (`x:<exp>:f`), XP, AC, título (lista em Perfil > Títulos), souvenir próprio (`exp-concha`, `exp-vela`; não se vendem na loja).
- Dados: `data/expedicoes.json`, gerado por `tools/build_expedicoes.py` (workflow "Gerar expedições"): percurso a pé via OSRM/OpenStreetMap por localidades-chave; postais e pontos do Wikidata com foto da Commons (licença livre) até 600 m do percurso. Para criar uma expedição nova, juntar uma entrada a `EXPS` no script e correr o workflow.
- Lotes: lote 1 com 14 expedições e lote 2 com 51 (`tools/exp_lote2.py`), 65 no total, em todos os continentes e com cadeias de 2 a 5 partes. Lote 2: Rota Vicentina (Pescadores 1 e 2, Serra da Estrela, Porto a Tui), Caminho Francês 3 a 5, Sarria a Santiago, Inglês, Fisterra, Norte (Irun a Bilbau), West Highland Way 1 a 3, Muralha de Adriano 1 e 2, Tour do Mont Blanc 1 a 3, Via Francigena (Toscana e Roma), GR20, GR221, Coast to Coast 1 e 2, South West Coast Path, Wicklow Way, Lycian Way, Hakone, Everest Base Camp, Jordan Trail, Shimanami Kaido, Otter Trail, Kilimanjaro, Congo-Nile, Appalachian Trail (Geórgia e Smokies), John Muir, Grand Canyon, West Coast Trail, Chilkoot, Torres del Paine, Vale Sagrado, Santiago a Valparaíso, Overland Track, Kokoda, Cape to Cape, Queen Charlotte, Abel Tasman, Milford e Laugavegur.
- Cada uma tem souvenir próprio (`exp-*`, flag v[5] na linha de SOUV; arte em `assets/souvenirs/exp-<id>.webp`), título e postal lendário final. Os percursos usam rotas a pé entre localidades-chave (troços de montanha ou sem caminho no mapa em linha reta, marcados com `True` nos pontos), por isso os km podem diferir dos oficiais.
- Fotos e licenças dos postais revistas à mão (lote 2): `FIM_MANUAL` (finais escolhidos) e `FOTO_MA` (ficheiros recusados, como mapas ou memoriais) em `tools/build_expedicoes.py`. Algumas etapas ficam sem postal quando não há foto livre perto do percurso.
- Pendente de revisão manual antes da Play Store: fotos das expedições do lote 1 escolhidas automaticamente (sobretudo Kumano, Marraquexe, Imlil e América do Sul).
- Percurso no mapa principal (2026-12-02): com uma expedição ativa o mapa mostra a rota (feito a azul, resto tracejado), um marcador por etapa (carimbo, a cores quando feita), pontos de interesse e a posição (ponto vermelho); o nevoeiro abre ao longo do que já foi andado. Barra de progresso fixa no topo (`#expbar`): nome, etapa n/N, próxima paragem e km; tocar abre o detalhe e "Ver no mapa" enquadra o percurso (`expFit`, também ao começar). Camadas `exrest`/`exdone`; código `syncExpMap`, `renderExpBar`.
- Eventos: ao concluir uma etapa aparece o carimbo animado com o postal desbloqueado (`expStageFx`); ao passar num ponto de interesse o aviso mostra a foto.
- Explorar > Expedições tem 3 vistas: Lista (filtros por nível, "só disponíveis" e pesquisa sem acentos; cartões com foto do postal final, souvenir e recompensas, agrupados por continente), Mapa (mapa-mundo com um pino por expedição; cores: disponível, em curso, concluída, bloqueada; zoom 1 a 5) e Passaporte (carimbo, data, km e souvenir de cada expedição concluída + 6 emblemas de continente). Estado só em memória (`EXP_UI`).
- Prémio por continente: concluir todas as expedições de um continente dá uma vez 5000 XP, 2500 AC e um título (`EXP_CTT`, id `ec:<k>`, escolhível em Perfil > Títulos), guardado em `S.expCont`; o cartão de conclusão anuncia. Ainda sem avatar/capa novos por continente (precisariam de arte nova).
- Carimbos: arte feita no ChatGPT em folhas 4x4 sem texto (`assets/stamps/<chave>.webp`, 220 px): `ct-<EU|AF|AS|NA|SA|OC>` (continentes), `ex-<expedição>` (65) e `st-<expedição>-<n>` (etapas, n a partir de 1). `data/stamps.json` lista as chaves existentes; sem imagem usa-se o carimbo SVG (`expStamp`). Folhas e prompts em `tools/stamps_prompts/`.


## 9.13 A minha secretária (perfil)
Ecrã no perfil onde o jogador arrasta souvenirs e selos (expedições e continentes concluídos) para uma mesa de 4:5. Estado em `S.desk = {bg, it:[{k,x,y,s,r}]}` (k = `sv:<id>` ou `st:<chave do selo>`; x,y em % da mesa; s escala 0,4–3; r graus). Máx. 30 objetos; 5 fundos (madeira, mapa antigo, feltro, céu, noite). Controlos: − + ↺ ↻ ⬆ 🗑. Pré-visualização no perfil. O ecrã não se redesenha quando o estado muda (guarda em `renderAll`). Ideias seguintes: fundos como prémio de continente, postais, mostrar a secretária a amigos (depois da Play Store).

## 9.14 Acordeões por continente/transporte/país, mapa com zoom, Missões no Perfil (2026-12-02)
- Padrão acordeão (`ACC[scope]`, `accSection`, `bindAcc`): abre-se um grupo de cada vez, o estado vive em `ACC` porque o separador reabre a cada passo. Usado em Passaporte (continentes; abre por omissão o continente com mais visitados), Explorar > Expedições > Lista (continentes), Coleções > Bilhetes (um grupo por transporte; abre o do último bilhete) e Coleções > Postais (um grupo por país).
- Carimbos do passaporte em `.pstamps` (3 colunas, `min-width:0`) para a terceira coluna não ser cortada.
- Coleções > Souvenirs: filtros Todos / Já obtidos / Por obter e por continente (`SV_UI`, `svFilterHtml`).
- Mapa das expedições: zoom por pinça, roda e arrasto, com bolhas de agrupamento (raio 24 px) que ampliam ao toque (`EXP_WV`, `wZoomAt`, `wRender`).
- Missões e estatísticas saíram de Explorar e estão em Perfil > Missões e estatísticas (`miss`).
- Botão ⏩ "Terminar viagem" substitui o +100 passos: conclui já a viagem de transporte ativa (`completeTravel`); sem viagem, mostra aviso.
- Com um separador aberto os botões do HUD ficam tapados (separadores ocupam o ecrã inteiro); os testes fecham o separador primeiro.
- Testes: T29, T42, T39 adaptados aos acordeões; novos T52 a T54. Bateria completa: 608 verificações OK.
- Coleções > Locais e Postais em dois níveis, continente > país (`twoLevel`, `placesHtml`, totais em cache `plcTotals`): cada nível abre um de cada vez (`ACC.pl`/`ACC.plc`, `ACC.pc`/`ACC.pcc`); abre por omissão o país do último local/postal. Locais mostra por país Cidades, Capitais e Monumentos (descobertos / total) com data. Teste T55; bateria completa 615 verificações OK.
- HUD (2026-12-02): saiu o chip "CH x/195" (continua no Perfil); a mensagem (passos guardados, passos em falta ou moedas ganhas na viagem) passou a linha própria `.hud-msg` por baixo da barra; a linha dos botões fica com moedas à esquerda (curtas a partir de 10 000: 41,5k, 1,25M; valor completo no título, `coinsShort`) e botões à direita. Teste T56; bateria 620 verificações OK.
- Janela de viagem (2026-12-02): caixa "Pesquisar destino" (`#plSearch`, `planSearchList`, `bindPlanSearch`) por cima da lista de destinos: escreve-se uma cidade, capital ou monumento de todo o mundo (sem acentos, até 8 sugestões, capitais primeiro); tocar numa sugestão define-a como destino (a lista fica com ela no topo). Teste T57; bateria 625 verificações OK.
- Lote de 2026-12-02 (final): Títulos e Diário agrupados em acordeões (`accSection('tt'|'dia', …)`); contagens por continente na lista de expedições respeitam os filtros (`expListHtml`, `tot = l`); a janela do país/modal tem uma cruz fixa no canto superior direito (`#mX`, `.cardw`) em vez dos botões "Fechar" e clicar num separador da barra inferior fecha o modal; grupos de bilhetes com inicial maiúscula (`capF`); conquistas agrupadas por família, mostrando o escalão em curso (ex. "V/VI") e abrindo os outros ao toque (`AO`, `achRow`); filtro por raridade clicável nos postais (`PC_UI.r`).
- Souvenirs: o galo da loja foi substituído pelo pastel de nata (`pastel`, `assets/souvenirs/pastel.webp`, desenhado em SVG); mantém-se o galo `exp-galobarcelos` como recompensa da expedição. Migração em `loadState` converte `sv.galo`, a secretária e o diário para `pastel`.
- Mapa das expedições: `WZMAX = 60` e correção da linha horizontal que cortava a Rússia e as Fiji (anti-meridiano, longitudes desenroladas em `ring`).

## 9.15 Loja e Passaporte dentro do Perfil (2026-12-02)
- Barra inferior: Mapa · Explorar · Coleções · Perfil · Loja. O Passaporte passou a ser subpágina do Perfil (`'passport'` em `SUBS`, botão voltar `subBack`, cartão `#btnPass`); a bolinha de carimbos novos (`badgePassport`) está agora no separador Perfil.
- Separador Loja (`shopTabHtml`, `bindShop`): saldo de AC; "Loja de <país>" com os souvenirs do país onde o jogador está (só se compram lá, `svHere`); "Souvenirs de viagem" (8, `SOUV` com v[6]=1 e país vazio, compram-se em qualquer lado, 500–2000 AC); "Capas de passaporte" (8 novas, `COVER_PRICE` 1000–3500 AC, `buyCover`, botão Usar/Em uso). O cartão de loja saiu de Explorar e de Coleções > Souvenirs.
- As capas da loja guardam-se em `S.covers` como as outras mas não contam para a conquista das capas (`m.Covers`).
- Arte: gerada no ChatGPT (folhas 4x2) e recortada por script: `assets/capas/{ruby,emerald,violet,lagoon,sunset,ivory,rose,graphite}.webp` (400x600) e `assets/souvenirs/{bussola,chapeuexp,lampiao,mapavelho,maquina,mochila,globoterra,sinonavio}.webp` (220x220); o pastel de nata também foi refeito no ChatGPT.
- Testes: novo T61; T6, T29, T41, T43, T46 ajustados. Total de souvenirs: 298 (290 de países e expedições + 8 da loja).
