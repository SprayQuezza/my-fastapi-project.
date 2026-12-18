# my-fastapi-project

Два микросервиса на FastAPI с хранением данных в SQLite:

| Сервис | Папка | Описание |
|---|---|---|
| ToDo | `todo_app/` | CRUD для списка задач |
| Short URL | `shorturl_app/` | Сокращение ссылок, редирект и статистика |

Документация (Swagger UI) доступна по адресу `/docs` каждого сервиса.
Файл БД лежит в `/app/data` (в контейнере это том). Путь можно изменить переменной окружения `DB_PATH`.

## Локальный запуск (без Docker)

```bash
cd todo_app
pip install -r requirements.txt
DB_PATH=./data/todo.db uvicorn main:app --port 8000

cd ../shorturl_app
pip install -r requirements.txt
DB_PATH=./data/shorturl.db uvicorn main:app --port 8001
```

## Запуск в Docker

```bash
docker build -t <ваш_логин_hub>/todo-service:latest todo_app/
docker build -t <ваш_логин_hub>/shorturl-service:latest shorturl_app/

docker volume create todo_data
docker volume create shorturl_data

docker run -d -p 8000:80 -v todo_data:/app/data <ваш_логин_hub>/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data <ваш_логин_hub>/shorturl-service:latest
```

- ToDo: http://localhost:8000/docs
- Short URL: http://localhost:8001/docs

## Публикация на Docker Hub

```bash
docker login
docker push <ваш_логин_hub>/todo-service:latest
docker push <ваш_логин_hub>/shorturl-service:latest
```

## Примеры curl

ToDo:
```bash
curl -X POST localhost:8000/items -H 'Content-Type: application/json' \
     -d '{"title":"Купить молоко","description":"2 литра"}'
curl localhost:8000/items
curl localhost:8000/items/1
curl -X PUT localhost:8000/items/1 -H 'Content-Type: application/json' \
     -d '{"title":"Купить молоко","completed":true}'
curl -X DELETE localhost:8000/items/1
```

Short URL:
```bash
curl -X POST localhost:8001/shorten -H 'Content-Type: application/json' \
     -d '{"url":"https://example.com/very/long/url"}'
curl -i localhost:8001/<short_id>      # редирект (307)
curl localhost:8001/stats/<short_id>   # JSON с информацией о ссылке
```

## Проверка сохранности данных

```bash
docker ps                      # найти ID контейнера
docker restart <container_id>  # или docker rm -f и docker run с тем же томом
curl localhost:8000/items      # задачи на месте
```

## Загрузка на GitHub

```bash
git init
git add .
git commit -m "FastAPI todo and short url services"
git branch -M main
git remote add origin https://github.com/<логин>/my-fastapi-project.git
git push -u origin main
```
