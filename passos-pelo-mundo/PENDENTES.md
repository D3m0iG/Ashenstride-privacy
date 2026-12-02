# Stepyssey: trabalho da noite de 2026-11-30 (pontos 5 a 8)

## Estado: tudo feito e publicado
- [x] Ponto 5 conquistas (52, com 25 emblemas do ChatGPT) - ESPEC 9.4, testes T40
- [x] Ponto 6 capas e identificação (11 capas do ChatGPT) - ESPEC 9.5, testes T41
- [x] Ponto 7 postais (4019 com foto da Wikimedia Commons, 5 molduras) - ESPEC 9.6, testes T42
- [x] Ponto 8 souvenirs e loja (30, arte do ChatGPT) - ESPEC 9.7, testes T43
- [x] Bateria completa: 486 verificações, tudo OK

## Arte em falta
Nenhuma. O Chrome esteve sempre disponível; não foi preciso usar imagens feitas em código.
Os originais do ChatGPT estão em Downloads/stepyssey-arte no PC do Luis (capas e folhas de souvenirs) e em Downloads (folhas de emblemas e bilhetes).

## Feito a 2026-12-01
- Postais em pé com 5 molduras verticais (4616 postais, 613 em pé).
- Souvenirs: 225 (um ou dois por país, os 195 países cobertos), com escalão de 2000 AC.
- Decidido pelo Luis: seleção nacional e selos ficam como estão.

## Para o Luis decidir ou rever
1. Partilhar postal como imagem (como os bilhetes): por fazer.
2. Preços dos souvenirs (250 a 2000 AC) e recompensas das conquistas: afinados por estimativa; rever depois de jogar uns dias.
3. Mais capas (compradas com AC, por nível) e mais conquistas (53 hoje, objetivo ~150).
4. Verificação legal das licenças das fotos antes da Play Store. Atenção: a licença vem do campo automático da Commons e pode estar errada em casos pontuais (ex.: a foto da Torre Eiffel aparece como PD); convém rever os postais lendários à mão.
5. Cerca de 800 lugares continuam sem postal por a foto ser pequena (menos de 900 px) ou demasiado estreita.
6. Redes a pé das ilhas (pipeline do GitHub ainda a correr): depois atualizar transportes, seleção dos países insulares e bateria.
7. Antes da Play Store: dados pesados para o Cloudflare R2; cópia de segurança do progresso; app Android com Health Connect; nome na Play Console; ícone quadrado.
8. Fora do roteiro: expedições temáticas, eventos temporários, paragens de autocarro reais.

- Perfil novo feito (cartao do viajante, passaporte, 4 conquistas favoritas, diario e estatisticas em subpaginas, titulos). Avatares feitos (24). Feito (2026-12-01): avatar na pagina do passaporte, titulos a escolha e +10 titulos de feitos. Falta: esconder botoes de teste (+100 passos, escala) na versao final.

## Guardado para mais tarde (pedido do Luis em 2026-12-01: nao esquecer)
- **Expedicoes**: viagens longas com objetivo (ex.: atravessar um continente a pe em 30 dias) e recompensa final. Desenhar com calma antes de fazer (regras, estado, testes). Recomendado Sonnet high ou Fable para o desenho.
- **Eventos temporarios**: eventos com datas, missoes e souvenir exclusivo (ex.: semana dos mercados de Natal). Precisa de maneira de ativar eventos sem nova versao; so depois da Play Store.

## Estado 2026-12-01 (tarde)
- Postais: 5417 de 6424 candidatos (226 sem foto aceite; restantes sem foto na Wikidata). Rever licenças dos lendários antes da Play Store.
- Autocarros reais (ideia guardada para mais tarde, por decisão do Luis: para já fica assim): 2.ª passagem só para capitais e cidades com mais de 200 000 habitantes, com pedidos pequenos por cidade, para garantir a estação real nas cidades grandes de todos os países (125 de 245 territórios ainda não têm nenhuma).
- Autocarros reais: integrados (T49). `data/autocarros.json` cobre ~3300 das 14 000 cidades com paragem (OSM de 8 grupos de países + Wikidata); as restantes usam o centro da cidade. 2.ª passagem (2026-12-01): workflow `build-bus-cidade.yml` pede ao Overpass, cidade a cidade (raio de 5 km, 5 cidades por pedido), as capitais e cidades com mais de 200 000 habitantes que ainda não têm estação. Para cobrir mais: repetir quando o Overpass público estiver livre (`build-bus-op.yml`) ou com a Geofabrik em ficheiros mais pequenos (sub-regiões da China, Índia, EUA, Brasil, Rússia, Japão, França, Alemanha).
- Guardado para mais tarde (NÃO esquecer): expedições (desenhar com cuidado; Sonnet high/Fable) e eventos temporários (só depois da Play Store).
- Postais sem foto: resolvido com 12 ilustrações por continente (cidade/monumento). Ideia futura: mais variantes por continente.

## Expedições (decidido 2026-12-01, a fazer)
- Menu próprio dentro do separador Explorar. Uma activa de cada vez; se o jogador sair a meio, ao voltar recomeça do zero (obriga a terminar). Os passos contam também para o descobrimento normal.
- Cadeias encadeadas: a parte 1 de cada cadeia está aberta; a parte 2 pede a parte 1; a partir da parte 3 pede também ter concluído a parte 1 de outra cadeia.
- Tamanhos: fáceis (30-50 km), médias (~100 km), difíceis (até 150 km). **Criar várias expedições no futuro nestes 3 níveis** (Francês partido em partes, Via Francigena, Trilho Inca, etc.).
- Cada expedição: carimbos por etapa, postais exclusivos ao longo do percurso, 1 postal lendário de conclusão, XP, título e souvenir próprio.
- Primeiras duas: Caminho Português (Tui → Santiago, ~118 km; souvenir concha de vieira) e Lisboa → Fátima (~125-130 km; souvenir vela de peregrino; título "Peregrino de Fátima").
- Pendente depois: mais expedições; eventos temporários (só depois da Play Store).
- Expedições: feitos os lotes 1 e 2 (65 no total, ver ESPEC 9.12), com souvenir de prémio cada. Fotos e licenças do lote 2 revistas à mão; falta rever à mão as do lote 1 (Kumano, Marraquexe, Imlil, América do Sul) antes da Play Store.
- Expedições mais atrativas (2026-12-02): feito percurso no mapa + barra de progresso + evento de etapa, filtros, cartões com foto, mapa-mundo, passaporte, prémio por continente e carimbos novos em imagem. Ideias que ficam: avatar/capa de prémio por continente (precisa de arte); desafios com tempo (ponto 6, só depois da Play Store).

## Amigos e envio de postais (decidido 2026-12-01: só depois da Play Store)
- Ideia: amigos na app e oferecer postais. Precisa de servidor (contas, amigos, caixa de entrada), RGPD, denunciar/bloquear (exigido pela Play Store) e proteção contra batota.
- Opções ponderadas: A) sem servidor (ligação ou código para oferecer um postal, códigos de amigo); B) servidor leve (contas anónimas, caixa de entrada; ex. Cloudflare); C) só depois da Play Store.
- Escolhido: C, tudo fica para depois da Play Store. Quando chegar a altura, recomendado fazer a A como primeiro passo e deixar a caixa de entrada preparada para a B, e desenhar a segurança/privacidade do servidor com cuidado (Fable pode compensar).
