# Ferramentas dos resumões em vídeo

- `tts.py`: gera a narração com edge-tts. Português = `pt-BR-FranciscaNeural` (rate -6%); trechos em inglês = `en-US-AvaNeural` (rate -12%).
- `render_resumao.py`: monta cada capítulo em MP4 vertical 1080x1920 (emoji, frase grande, tradução, legenda palavra por palavra com o inglês em azul, contagem "Pense…" antes da resposta).
- `roteiro_ingles.py`: roteiro do Resumão de Inglês. Texto entre `{chaves}` é falado pela voz inglesa.

Uso: `python3 render_resumao.py roteiro_ingles ../ingles/resumao "Resumão de Inglês"`
Aulas: `AULAS=1 PREFIX=a python3 render_resumao.py aulas_ingles ../ingles/aulas "Aula de Inglês"` (idem `aulas_portugues`). `patch_aulas.py` coloca a tela "Aulas narradas" num app.
(cada capítulo fica com menos de 20 MB por causa do limite do jsDelivr)
