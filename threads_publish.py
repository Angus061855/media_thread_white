"""Wait for Meta's container state; never recreate a post on a publish error."""
import time
import requests

BASE = 'https://graph.threads.net/v1.0'


def publish_container(user_id, token, container_id):
    headers = {'Authorization': f'Bearer {token}'}
    for attempt in range(6):
        response = requests.get(f'{BASE}/{container_id}',
                                params={'fields': 'id,status,error_message'},
                                headers=headers, timeout=30)
        state = response.json()
        status = state.get('status')
        print(f'Container {container_id}: {status or "not readable yet"}')
        if status == 'PUBLISHED':
            print('Container already published; do not publish again')
            return None
        if status in ('ERROR', 'EXPIRED'):
            raise RuntimeError(f'Container {status}: {state.get("error_message", "unknown")}')
        error = state.get('error', {})
        if error and error.get('code') not in (24, 100):
            raise RuntimeError(f'Container lookup failed: {error.get("code")}/{error.get("error_subcode")}')
        if status == 'FINISHED':
            result = requests.post(f'{BASE}/{user_id}/threads_publish',
                                   data={'creation_id': container_id},
                                   headers=headers, timeout=30).json()
            if result.get('id'):
                media_id = result['id']
                print(f'Published media: {media_id}')
                receipt = requests.get(f'{BASE}/{media_id}',
                                       params={'fields': 'id,permalink,timestamp'},
                                       headers=headers, timeout=30)
                if receipt.ok:
                    print(f'Published receipt: {receipt.json()}')
                return media_id
            error = result.get('error', {})
            # Only retry a definite rejection that says the container is not yet
            # visible. Timeouts/connection failures propagate without re-posting.
            if not (error.get('code') == 24 and error.get('error_subcode') == 4279009):
                raise RuntimeError(f'Publish rejected: {error.get("code")}/{error.get("error_subcode")}')
            print('Meta publish endpoint cannot see ready container yet; recheck same ID')
        if attempt < 5:
            time.sleep(60)
    raise RuntimeError(f'Container {container_id} not publishable after five minutes')


def publish_text(user_id, token, text):
    response = requests.post(f'{BASE}/{user_id}/threads',
                             headers={'Authorization': f'Bearer {token}'},
                             data={'media_type': 'TEXT', 'text': text}, timeout=30)
    result = response.json()
    if not result.get('id'):
        error = result.get('error', {})
        raise RuntimeError(f'Create rejected: {error.get("code")}/{error.get("error_subcode")}')
    print(f'Created container: {result["id"]}')
    return publish_container(user_id, token, result['id'])
