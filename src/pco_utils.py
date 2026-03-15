import logging
import sys
import os
import pypco

pco = pypco.PCO(os.environ.get('PCO_APP_ID'), os.environ.get('PCO_APP_SECRET'))

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(handler)


def log_iterator(pco_iter):
    for x in pco_iter:
        logger.debug(x)


def create_list_from_pco_iter(pco_iter):
    pco_list = []
    pco_list.extend(pco_iter)
    return pco_list


def get_service_types():
    url = '/services/v2/service_types'
    service_types = pco.iterate(url)
    return service_types


def get_service_type_by_name(name):
    for service_type in get_service_types():
        if service_type['data']['attributes']['name'].lower() == name.lower():
            return service_type['data']


def get_future_plans(service_type_id):
    return pco.iterate(f'/services/v2/service_types/{service_type_id}/plans', filter='future')


def get_next_future_plan(service_type_id):
    future_plans = create_list_from_pco_iter(get_future_plans(service_type_id))
    future_plans.sort(key=lambda x: x['data']['attributes']['sort_date'])

    return future_plans[0]


def get_plan(service_type_id, plan_id):
    return pco.get(f'/services/v2/service_types/{service_type_id}/plans/{plan_id}')


def get_plan_team_members(service_type_id, plan_id, team_id=None):
    if team_id:
        params = {'where[team_id]': team_id}
        return pco.iterate(f'/services/v2/service_types/{service_type_id}/plans/{plan_id}/team_members', **params)
    return pco.iterate(f'/services/v2/service_types/{service_type_id}/plans/{plan_id}/team_members')


def get_plan_needed_positions(service_type_id, plan_id, team_id=None):
    if team_id:
        params = {'where[team_id]': team_id}
        return pco.iterate(f'/services/v2/service_types/{service_type_id}/plans/{plan_id}/needed_positions', **params)
    return pco.iterate(f'/services/v2/service_types/{service_type_id}/plans/{plan_id}/needed_positions')


def schedule_person_for_position(service_type_id, plan_id, team_position_name, person_id, prepare_notification=False):
    payload = pco.template(
        'PlanPerson',
        {
            'person_id': person_id,
            'team_position_name': team_position_name,
            'prepare_notification': prepare_notification,
            'status': 'C'
        }
    )
    return pco.post(f'/services/v2/service_types/{service_type_id}/plans/{plan_id}/team_members', payload=payload)


def get_members_of_team(team_id):
    return pco.iterate(f'/services/v2/teams/{team_id}/people')


def get_person_from_team(team_id, name):
    params = {'where[name_like]': name}
    return pco.get(f'/services/v2/teams/{team_id}/people', **params)['data'][0]
