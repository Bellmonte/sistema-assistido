# Reuniões

Uma pasta por reunião: `AAAA-MM-DD-<assunto>/`.

- As anotações brutas, do jeito que foram feitas no dia, ficam como `raw.<ext>` (ou
  `<nome>-raw.<ext>`) dentro da pasta, e ficam FORA do git, por segurança. O `.gitignore` já
  cobre os dois formatos.
- A ata destilada pela skill `ata-reuniao` fica como `ata.md`, versionada. O `.docx` e o `.pdf`
  gerados a partir dela são regeneráveis e também ficam fora do git.
- Anotação com nome de pessoa de fora do time ou dado sensível é anonimizada antes de virar ata.
