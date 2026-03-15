import json
import os

if __name__ == '__main__':
    with open('env.json', 'r') as env_f:
        env = json.loads(env_f.read())
        for key, value in env.items():
            os.environ[key] = value

    from src.lambda_function import lambda_handler

    with open('update.json', 'r') as f:
        event = json.loads(f.read())
        lambda_handler(event, None)
