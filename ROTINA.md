# Rotina diária do MODA (card quadrado + reel)

Esta é a rotina que a tarefa agendada segue todos os dias. Ela prepara uma publicação sobre a prática da docência em Arte na Educação Profissional e Tecnológica (EPT) para o Instagram @moda.docente.

## Passo a passo

1. **Escolher o tema.** Abra `pautas/pauta.json` e pegue o primeiro tema com `"status": "pendente"`. Quando todos estiverem feitos, crie 10 temas novos sobre a prática docente em Arte na EPT, sem repetir os anteriores, e continue.
2. **Pesquisar e conferir.** Pesquise na web as fontes do tema e confira cada afirmação (leis, resoluções, artigos, números). Prefira fontes oficiais (Planalto, MEC, CNE). Nada de dado inventado. Se uma afirmação não puder ser conferida, deixe de fora.
3. **Escrever a pauta do dia** em `pautas/AAAA-MM-DD.json`, no modelo de `pautas/2026-12-18.json`:
   - `serie`: "Prática docente · Arte na EPT"
   - `titulo`: frase curta e forte (até 8 palavras)
   - `chamada`: uma frase que explica o título
   - `pontos`: 3 pontos práticos, cada um com até 22 palavras
   - `fonte`: a referência principal, curta
   - `legenda`: 3 a 5 frases, com uma pergunta para a audiência no fim
   - `hashtags`: 6 a 8, sempre com #ArteNaEPT e #MODAdocente
4. **Cuidados de conteúdo.** Trate religiões de matriz africana, indígenas e todas as crenças como arte, história e cultura, sem ensinar ritos e sem inventar fundamentos (siga a seção "Cuidados" do material "Orixás para o MODA"). Tom de colega professor, em português do Brasil, sem jargão desnecessário.
5. **Gerar as peças:** `python3 modelo/gerar.py pautas/AAAA-MM-DD.json`. Saem em `publicacoes/AAAA-MM-DD/`: `card.jpg` (1080×1080), `reel.mp4` (9:16, com música autoral), `capa.jpg` e `legenda.txt`.
6. **Conferir visualmente:** abra o card e 3 quadros do reel. Texto não pode sobrepor nada nem sair da moldura.
7. **Publicar os arquivos no site** (`git add`, `commit`, `push`). Atualize `pautas/pauta.json` (status `"feito"` e a data). Os arquivos ficam em `https://gomesreuel.github.io/moda-diario/publicacoes/AAAA-MM-DD/`. Espere o site atualizar e confira que o card e o reel abrem nesse endereço.
8. **Pedir aprovação a Reuel** com uma mensagem que mostre o card, o reel e a legenda. Só publique no Instagram depois de um "sim" dele nesta sessão. Sem resposta, não publique: a peça fica pronta no site para ele aprovar depois.
9. **Publicar no Instagram** (conta moda.docente, conector `instagram` do Windsor.ai, conta 17841455762536196), depois do "sim":
   - `create_image_post` com `image_url` do card e a legenda;
   - `create_video_post` com `video_url` do reel, `cover_url` da capa, `share_to_feed: true` e a mesma legenda.
   - Marque `is_ai_generated: true` nos dois.
10. **Registrar** o resultado (ids das publicações) em `publicacoes/AAAA-MM-DD/publicado.txt`, fazer commit e avisar Reuel em uma linha.
