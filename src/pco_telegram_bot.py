import json
import logging
from datetime import datetime
from .pco_utils import get_next_future_plan, get_plan_team_members, get_service_type_by_name, create_list_from_pco_iter, \
    get_plan_needed_positions, log_iterator, get_person_from_team, schedule_person_for_position
from .telegram_utils import send_message, generate_inline_keyboard_markup, update_message, convert_raw_entites
import sys
import asyncio

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(handler)


def get_needed_positions(config_event):
    if 'service_type_id' in config_event:
        service_type = config_event['service_type_id']
    else:
        service_type = get_service_type_by_name(config_event['service_type_name'])['id']

    team_id = config_event.get('team_id', None)

    next_plan = get_next_future_plan(service_type)
    plan_datetime = datetime.strptime(next_plan['data']['attributes']['sort_date'], "%Y-%m-%dT%H:%M:%SZ")

    if 'positions' in config_event:
        positions = config_event['positions']

        team_members = create_list_from_pco_iter(
            get_plan_team_members(service_type, next_plan['data']['id'], team_id))
        for person in team_members:
            if person['data']['attributes']['status'] == 'C':
                if person['data']['attributes']['team_position_name'] in positions:
                    positions[person['data']['attributes']['team_position_name']] -= 1
    else:
        logger.info('using needed positions')
        positions = {}
        needed_positions = create_list_from_pco_iter(
            get_plan_needed_positions(service_type, next_plan['data']['id'], team_id))
        log_iterator(needed_positions)
        for position in needed_positions:
            name = position['data']['attributes']['team_position_name']
            qty = position['data']['attributes']['quantity']
            positions[name] = qty

    inline_keyboard = create_inline_keyboard(service_type, next_plan['data']['id'], team_id, positions)
    return positions, plan_datetime.strftime("%b %-d %-I:%M %p"), inline_keyboard


def send_needed_positions_message(event, needed_positions, plan_date, inline_keyboard):
    pos_msg = ""
    for key, val in needed_positions.items():
        if val > 0:
            pos_msg += f"*{key}*: {val} needed \n"
    message = event['message_template'].format(f'{event["service_type_name"]} {plan_date}', pos_msg)
    message = message.replace('-', '\\-')
    asyncio.run(send_message(event['telegram_chat_id'], message, inline_keyboard))


def create_inline_keyboard(service_type_id, plan_id, team_id, positions):
    options = []
    for name in positions:
        options.append((
            name,
            f'{service_type_id};{plan_id};{team_id};{name}'
        ))
    
    return generate_inline_keyboard_markup(options)


def claim_position(update):
    first_name = update['callback_query']['from']['first_name']
    last_name = update['callback_query']['from']['last_name']
    msg_id = update['callback_query']['message']['message_id']
    chat_id = update['callback_query']['message']['chat']['id']
    text = str(update['callback_query']['message']['text'])
    entities = update['callback_query']['message']['entities']
    inline_keyboard = update['callback_query']['message']['reply_markup']['inline_keyboard']
    data = str(update['callback_query']['data']).split(';')
    service_type_id = data[0]
    plan_id = data[1]
    team_id = data[2]
    position = data[3]

    pco_person = get_person_from_team(team_id, f'{first_name} {last_name}')
    schedule_person_for_position(service_type_id, plan_id, position, pco_person['id'])
    
    # new_inline_keyboard = [[subelmt for subelmt in elmt if subelmt['text'] != position] for elmt in inline_keyboard]
    new_inline_keyboard = {'inline_keyboard': [button for button in inline_keyboard if button[0]['text'] != position]}

    length = len(position) + 8
    offset = text.find(position)
    entities.append({
        'offset': offset,
        'length': length,
        'type': 'strikethrough'
    })

    asyncio.run(update_message(chat_id, msg_id, text, entities, new_inline_keyboard))


if __name__ == '__main__':
    with open('event2.json', 'r') as json_file:
        event = json.loads(json_file.read())

    logging.info(event)
    needed_positions, plan_date = get_needed_positions(event)
    logger.debug(plan_date)
    logger.debug(needed_positions)
    send_needed_positions_message(event, needed_positions, plan_date)
