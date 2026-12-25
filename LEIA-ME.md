# Cantinho dos Vídeos

Aplicativo de vídeos para criança pequena: ela só vê o que os pais liberaram.

- **Abrir o aplicativo:** https://felipefontana-ia.github.io/cantinho-videos/
- **Versão atual:** 2.2 (aparece no canto de baixo, à esquerda)
- **Área dos pais:** segurar o cadeado por 3 segundos e digitar o PIN

O aplicativo que roda nos celulares é o do endereço acima. Mudar um arquivo desta pasta não muda nada
nos celulares até a mudança ser publicada.

## O que ele faz

**Para a criança**
- Capas grandes, sem sugestões do YouTube e sem busca.
- Tela cheia: vídeo curto em pé, vídeo longo deitado.
- Deslizar para cima passa para outro vídeo; para baixo, volta ao anterior.
- Grupos por figurinhas e hora do soninho (só vídeos calmos no horário escolhido).

**Para os pais**
- Liberar vídeos colando o link, ou uma playlist inteira, que se atualiza sozinha.
- Descobrir vídeos: catálogo pronto com 2.020 vídeos (1.715 longos e 305 curtos) de 21 canais cristãos ou bem calmos.
- Resumo do que foi assistido.
- Mesma lista em todos os celulares da família, por código.

## O que tem na pasta

| Arquivo | Para que serve |
|---|---|
| `index.html` | O aplicativo inteiro |
| `catalogo.json` | Os vídeos do Descobrir |
| `sw.js` e `manifest.webmanifest` | Permitem instalar na tela de início |
| `icon.svg`, `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` | Ícones |
| `ferramentas/catalogo.py` | Refaz o catálogo (canais e filtros ficam aqui) |
| `ferramentas/teste.js` | Confere os grupos e a hora do soninho |
| `.claude/` (oculta) | Anotações para o Claude continuar de onde parou |
| `.git/` (oculta) | Histórico de todas as versões. Não apagar |

Os arquivos do aplicativo precisam ficar soltos na pasta principal: é assim que o site os encontra.

## Histórico

| Versão | Data | O que mudou |
|---|---|---|
| 2.2 | 23/12/2026 | Tela cheia; vídeos curtos e escolha entre curto e longo |
| 2.1 | 23/12/2026 | Só conteúdo cristão e os canais mais tranquilos |
| 2.0 | 23/12/2026 | Saíram os canais agitados |
| 1.9 | 23/12/2026 | Descobrir vídeos, grupos por figurinhas, hora do soninho e resumo |
| 1.8 | 20/12/2026 | Vídeos e playlists não se repetem |
| 1.7 | 20/12/2026 | Próximo vídeo sorteado; deslizar para baixo volta |
| 1.6 | 20/12/2026 | Deslizar troca de vídeo |
| 1.5 | 19/12/2026 | Número da versão na tela |
| antes | 19/12/2026 | Primeira versão, playlists e lista igual em todos os celulares |
