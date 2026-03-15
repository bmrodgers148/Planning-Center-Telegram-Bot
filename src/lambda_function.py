import json
from .pco_telegram_bot import get_needed_positions, send_needed_positions_message, claim_position

def lambda_handler(event, context):
    if 'requestContext' in event and 'body' in event:
        update = json.loads(event['body'])
        claim_position(update)
    else:
        needed_positions, plan_date, inline_keyboard = get_needed_positions(event)
        send_needed_positions_message(event, needed_positions, plan_date, inline_keyboard)


    return {
        'statusCode': 200,
        'body': json.dumps('Hello from Lambda!')
    }
