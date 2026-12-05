import os,json,requests
from threads_publish import publish_container
item=json.load(open('recover_failed_8.json'))
headers={'Authorization':'Bearer '+os.environ['NOTION_TOKEN'],'Notion-Version':'2022-06-28'}
r=requests.post('https://api.notion.com/v1/databases/'+os.environ['NOTION_DATABASE_ID']+'/query',headers=headers,json={'filter':{'and':[{'property':'主題','title':{'equals':item['topic']}},{'property':'狀態','status':{'equals':'待發'}}]}},timeout=30)

if not r.ok:
    print('Notion query diagnostic:',r.text)
    raise SystemExit(0)
pages=r.json()['results']
assert len(pages)==1, 'Expected exactly one matching pending Notion topic, found '+str(len(pages))
media=publish_container(os.environ['THREADS_USER_ID'],os.environ['IG_ACCESS_TOKEN'],item['container'])
r=requests.patch('https://api.notion.com/v1/pages/'+pages[0]['id'],headers=headers,json={'properties':{'狀態':{'status':{'name':'已發'}}}},timeout=30)
r.raise_for_status()
print('Recovered existing container; Notion status now published',media)
