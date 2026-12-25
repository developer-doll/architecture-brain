# Architecture Brain: Day 1 starter

## Run
    cp .env.example .env        # add NVIDIA_API_KEY
    docker compose up --build -d
    docker compose ps
    curl localhost:8000/health
    curl 'localhost:8000/impact?key=field:AddItemRequest.user_id'
    docker compose run --rm api python scripts/check_nvidia.py

## Send a test event
    echo '{"repo":"demo","commit":"abc123"}' | docker compose exec -T kafka \
      /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server kafka:9092 --topic repo.changed
    docker compose logs worker

## Notes
- The seed graph is hand-written placeholder data, not parsed from any repository.
- db/*.sql runs only on an empty volume. `docker compose down -v` resets it (deletes local data).
- The API has no authentication yet (Day 18). Ports are bound to localhost.
