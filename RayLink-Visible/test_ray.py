import ray,time
m={'from':{'id':7},'chat':{'id':7,'type':'private'},'date':time.time()}
assert ray.authorized(m,7) and not ray.authorized(m,8)
assert not ray.authorized(dict(m,date=0),7)
assert not ray.authorized(dict(m,chat=dict(id=7,type='group')),7)
def mock(path,data=None,timeout=None):
    if path=='tags':return dict(models=[dict(name='abc'),dict(name='x-cloud')])
    if path=='chat':return dict(message=dict(content='OK'))
    return {}
ray.oll=mock
assert 'abc' in ray.handle('/models') and ray.choices==['abc']
ray.handle('/use 1')
assert ray.handle('Hi')=='OK'
ray.handle('/stop')
assert not ray.model and not ray.history
ray.handle('/lock')
assert 'недействительно' in ray.handle('/confirm bad')
print('OK')
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
key='123456789:'+'A'*35
assert ray.parse_token('Token: '+key+'\nDone')==key
assert not ray.parse_token(key+' '+key)
assert not ray.parse_token('123:abc xyz')
with TemporaryDirectory() as d:
    ray.home=Path(d)
    ray.config=ray.home/'settings.json'
    ray.config.write_text('["invalid url", 1]')
    with patch('builtins.input',side_effect=['bad input',key]),patch.object(ray,'tg',return_value={'username':'test'}) as api,patch.object(ray.secrets,'token_hex',return_value='abc'),patch.object(ray,'updates',return_value=[dict(update_id=1,message=dict(m,text='/pair abc'))]):
        assert ray.connect()==7 and api.call_count==1
        assert ray.connect()==7
print('Pairing OK')
