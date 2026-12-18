- внутри impl используется model-view-controller-model
- в `model/` хранятся исходники LaTeX в `coursework/`, код и результаты проверок
- внутри `view/` используется source-tooling-build-model. Оформление лежит в `src/`, генераторы в `tooling/`, PDF и DOCX в `build/`
- роль контроллера выполняешь ты и скрипты из `controller/`

Каскад правок («подстрой», `align`, `propagate`, `cascade`):

- перед сборкой сравни SHA-256 рабочей копии `view/build/coursework.docx` с `view/build/_cache/coursework.docx.sha256`. Перенеси ручные правки в LaTeX и только после сверки обнови хеш обработанной редакции
- правь текст в `model/coursework/sections/`, порядок разделов задавай в `model/coursework/full.tex`
- сохраняй авторские формулировки и подстраивай под них остальной текст
- если менялся код, запусти `npm test` в `model/code/`
- запусти `./controller/build.sh` и проверь `view/build/coursework.pdf` и `view/build/coursework.docx`
- проверки через `./controller/text-ru.py` запускай только по запросу. Отчёты храни в `model/checks/` по правилам корневого `AGENTS.md`
- выделяй найденные фрагменты только в представлении проверенной редакции
