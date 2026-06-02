# LifeSync

Video: https://youtu.be/nL4RqNNtyek

## Descrição

LifeSync é uma plataforma de produtividade pessoal desenvolvida para auxiliar usuários no gerenciamento de tarefas, criação de hábitos e acompanhamento de progresso diário.

O sistema centraliza funcionalidades de organização pessoal em uma única aplicação, permitindo que usuários acompanhem metas, desenvolvam disciplina e visualizem sua evolução através de métricas e estatísticas.

## Funcionalidades

* Cadastro de usuários
* Login e autenticação
* Dashboard personalizado
* Gerenciamento de tarefas
* Prioridades de tarefas
* Controle de hábitos
* Sistema de streaks
* Analytics e estatísticas
* Perfil do usuário
* Interface responsiva

## Tecnologias Utilizadas

### Backend

* Python
* Flask

### Banco de Dados

* SQLite

### Frontend

* HTML
* CSS
* JavaScript

## Estrutura do Projeto

```text
final project/
│
├── database/
├── flask_session/
├── project/
│   ├── routes/
│   ├── services/
│   ├── static/
│   └── templates/
│
├── app.py
├── requirements.txt
├── README.md
└── database.db
```

## Como Executar

Instale as dependências:

```bash
pip install -r requirements.txt
```

Execute a aplicação:

```bash
python app.py
```

Acesse:

```text
http://127.0.0.1:5000
```

## Decisões de Design

O projeto foi desenvolvido utilizando Flask devido à sua simplicidade e flexibilidade.

SQLite foi escolhido por ser leve e suficiente para armazenar usuários, tarefas e hábitos.

A aplicação foi dividida em módulos para facilitar manutenção e organização do código.

## Uso de Inteligência Artificial

Ferramentas de IA foram utilizadas como apoio para revisão de código e auxílio na documentação.
Toda implementação, entendimento e validação das funcionalidades foram realizados pelo autor do projeto.

## Autor

Guilherme Rodrigues
