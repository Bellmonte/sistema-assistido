---
name: infografico
description: Monta um infográfico de uma página, com paleta neutra e sem marca de ninguém, a partir de título, até quatro números, até seis blocos e uma sequência de passos. Sai em HTML autocontido e, quando há Edge ou Chrome na máquina, em PNG de alta resolução. Use quando o usuário pedir "faz um infográfico disso", "uma imagem para resumir o resultado", "um card com os números". Módulo opcional infografico, ligado em sistema/config.json.
---

# Skill: infografico

## Antes de tudo

Confira que o módulo `infografico` está ligado (`modulos.infografico.ligado` em
`sistema/config.json`). Desligado, diga isso em uma frase, aponte a `.claude/rules/modulos.md` e
pare.

## Fluxo

1. **Escolher o que entra.** Uma peça diz uma coisa só. Tire do material o título que é a
   conclusão, no máximo quatro números com rótulo curto, e os blocos que explicam. O que não couber
   fica de fora, e não espremido. Número que entra tem fonte, e número inventado nunca entra.
2. **Escrever a descrição** em JSON, no formato do exemplo fictício
   `.claude/skills/infografico/exemplo-tempo-de-atendimento.json`, na pasta da demanda.
3. **Gerar**:

   ```bash
   python .claude/scripts/infografico.py <descricao.json> --png
   ```

   O HTML sai ao lado da descrição e o PNG junto. Se a peça cortar embaixo ou sobrar espaço, rode
   de novo com `--altura N`.
4. **Conferir a olho** a imagem antes de entregar: texto cortado, número quebrando linha, bloco
   vazio. Sem navegador, o HTML fica pronto e o print pode ser tirado dele.

## Guardrails

- A paleta é a do `.claude/skills/infografico/modelo.html`, em variáveis CSS. Logotipo, cor de
  marca e nome de empresa não entram na peça do modelo; quem quiser a própria identidade troca as
  variáveis no caderno dele.
- Dado real só entra agregado, e dado pessoal de terceiro nunca, pela `.claude/rules/seguranca.md`.
- Peça que sai para outra pessoa segue a `.claude/rules/documento-que-sai.md`.
