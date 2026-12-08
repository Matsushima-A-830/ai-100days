| model                          |       size |     params | backend    | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | ------: | --------------: | -------------------: |
| llama 8B Q4_K - Medium         |   4.58 GiB |     8.03 B | CPU        |       4 |           pp512 |         51.14 ± 7.25 |
| llama 8B Q4_K - Medium         |   4.58 GiB |     8.03 B | CPU        |       4 |          pp1024 |         48.21 ± 3.09 |
| llama 8B Q4_K - Medium         |   4.58 GiB |     8.03 B | CPU        |       4 |           tg128 |         10.29 ± 1.02 |

build: 6e782a1 (1)
