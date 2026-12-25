import os,sys,json,time,platform,shutil,secrets,subprocess
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from urllib.error import HTTPError

home=Path.home()/'.raylink'
config=home/'settings.json'
local=build_opener(ProxyHandler({}))
def request(url,data=None,timeout=45):
    body=None if data is None else json.dumps(data).encode()
    with local.open(Request(url,body,{'Content-Type':'application/json'}),timeout=timeout) as res:
        return json.load(res)

def tg(method,**data):
    result=request('https://api.telegram.org/bot'+token+'/'+method,data)
    if not result['ok']: raise RuntimeError()
    return result['result']

def oll(path,data=None,timeout=5):
    return request('http://127.0.0.1:11434/api/'+path,data,timeout)

def updates(offset):
    return tg('getUpdates',offset=offset,timeout=25,allowed_updates=['message'])

def authorized(m,uid):
    c=m.get('chat',{})
    return c.get('type')=='private' and c.get('id')==uid==m.get('from',{}).get('id') and 0<=time.time()-m.get('date',0)<120 and 'forward_origin' not in m

def pair():
    pin=secrets.token_hex(6)
    print('Отправь боту в личку в течение 5 минут: /pair '+pin)
    offset=0
    end=time.monotonic()+300
    while time.monotonic()<end:
        for u in updates(offset):
            offset=u['update_id']+1
            m=u.get('message',{})
            uid=m.get('from',{}).get('id')
            if uid and authorized(m,uid) and m.get('text')=='/pair '+pin and time.monotonic()<end:
                tmp=home/('settings-'+secrets.token_hex(8)+'.tmp')
                with tmp.open('x',encoding='utf8') as f:
                    json.dump([token,uid],f)
                os.replace(tmp,config)
                return uid
    sys.exit('Время истекло. Запусти снова.')

keys=[['📊 ПК','🔒 Блокировка'],['🧠 Модели','⚡ В памяти'],['▶ Ollama','⏹ Выгрузить'],['🧹 Новый чат','❓ Помощь']]
commands=dict(zip(sum(keys,[]),'/status /lock /models /ps /serve /stop /clear /help'.split()))
def send(s):
    for i in range(0,len(s),3500):
        tg('sendMessage',chat_id=owner,text=s[i:i+3500],reply_markup={'keyboard':keys,'resize_keyboard':True})

model=None
history=[]
pending=0
choices=[]
def handle(s):
    global model,history,pending,choices
    cmd,_,arg=commands.get(s,s).partition(' ')
    if cmd in ('/start','/help'):
        return ('RayLink • '+platform.node()+'\n/status — состояние ПК\n/lock — блокировка\n/serve — запустить сервер Ollama\n/models — список моделей\n/use 1 — загрузить первую\n/ps — модели в памяти\n/stop — выгрузить выбранную\n/clear — забыть диалог\nПосле выбора пиши вопросы обычным текстом.')
    if cmd=='/status':
        disk=shutil.disk_usage(Path.home())
        try: state=oll('version')['version']
        except Exception: state='нет связи'
        return f'{platform.node()} • {platform.system()} {platform.release()}\nПотоков CPU: {os.cpu_count()}\nСвободно: {disk.free/2**30:.1f} из {disk.total/2**30:.1f} ГиБ\nOllama: {state}\nВыбрано: {model or "—"}'
    if cmd=='/lock':
        code=secrets.token_hex(3)
        pending=(code,time.monotonic()+45)
        return 'Для блокировки за 45 секунд отправь /confirm '+code
    if cmd=='/confirm':
        check=pending
        pending=0
        if not check or arg!=check[0] or time.monotonic()>check[1]: return 'Подтверждение недействительно.'
        if os.name=='nt':
            import ctypes
            ok=ctypes.windll.user32.LockWorkStation()
        else:
            session=os.getenv('XDG_SESSION_ID')
            if not session: return 'Запусти RayLink в графической сессии Linux с XDG_SESSION_ID.'
            ok=subprocess.run(['loginctl','lock-session',session],timeout=8).returncode==0
        return 'Запрос блокировки отправлен.' if ok else 'Не удалось заблокировать экран.'
    if cmd=='/serve':
        try:
            oll('version')
            return 'Ollama уже работает.'
        except OSError: pass
        binary=shutil.which('ollama')
        if not binary: return 'Установи Ollama и открой терминал заново.'
        subprocess.Popen([binary,'serve'],env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11434',OLLAMA_NO_CLOUD='1'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(12):
            time.sleep(1)
            try:
                oll('version')
                return 'Сервер готов. Нажми /models'
            except OSError: pass
        return 'Сервер не ответил. Проверь ollama serve на ПК.'
    if cmd=='/models':
        choices=[v['name'] for v in oll('tags')['models'] if not v.get('remote_host') and 'cloud' not in v['name'].lower()]
        return ('Выбери через /use 1 и т. д.\n'+'\n'.join(f'{i}. {n}' for i,n in enumerate(choices,1))) if choices else 'Нет локальных моделей. На ПК выполни ollama pull qwen2.5:1.5b'
    if cmd=='/ps':
        return '\n'.join(v['name'] for v in oll('ps')['models']) or 'Память свободна от моделей.'
    if cmd=='/clear':
        history=[]
        return 'Контекст очищен.'
    if cmd=='/use':
        if not arg.isdecimal() or len(arg)>6 or not 1<=int(arg)<=len(choices): return 'Сначала /models, затем /use 1'
        name=choices[int(arg)-1]
        if oll('show',{'model':name}).get('remote_host'): return 'Облачная модель отключена.'
        oll('generate',{'model':name,'stream':False,'keep_alive':'10m'},300)
        model,history=name,[]
        return name+' готова. Напиши вопрос.'
    if not model: return 'Выбери модель через /models и /use 1'
    if cmd=='/stop':
        oll('generate',{'model':model,'stream':False,'keep_alive':0},60)
        model,history=None,[]
        return 'Модель выгружена.'
    if cmd.startswith('/'): return 'Список команд в /help'
    msgs=history[-8:]+[dict(role='user',content=s)]
    answer=oll('chat',dict(model=model,messages=msgs,stream=False,keep_alive='10m',options={'num_predict':1024}),300)['message']['content'].strip()
    if not answer: return 'Пустой ответ. Попробуй другую модель или короткий вопрос.'
    history=msgs+[dict(role='assistant',content=answer)]
    return answer

def parse_token(raw):
    import re
    # Accept a single token, including one embedded in BotFather's reply.
    found=re.findall(r'(?<![0-9])([0-9]{1,20}:[A-Za-z0-9_-]{25,100})(?![A-Za-z0-9_-])',raw)
    return found[0] if len(found)==1 else None

def connect():
    global token
    saved=None
    if config.exists() and '--reset' not in sys.argv:
        try:
            old,uid=json.loads(config.read_text(encoding='utf8'))
            if isinstance(old,str) and type(uid) is int and uid>0:
                saved=(old,uid)
        except (ValueError,TypeError):
            pass
    if config.exists() and not saved:
        print('Нужна новая привязка. Старые настройки заменятся после подтверждения.')
    while True:
        raw=saved[0] if saved else input('Вставь токен от @BotFather и нажми Enter (ввод виден): ')
        token=parse_token(raw)
        if not token:
            print('Нужен один токен вида 123456789:… без пробелов внутри. Скопируй его заново.')
            saved=None
            continue
        try:
            bot=tg('getMe')
        except HTTPError as e:
            if e.code not in (401,404): raise
            print('Telegram отклонил токен. Проверь актуальный токен в @BotFather.')
            saved=None
            continue
        print('Бот @'+bot['username'])
        if saved and raw==token: return saved[1]
        return pair()

def main():
    global token,owner
    os.umask(0o077)
    home.mkdir(mode=0o700,exist_ok=True)
    owner=connect()
    print('RayLink работает. Остановка: Ctrl+C')
    send('Подключён '+platform.node()+' • /help')
    offset=0
    while True:
        try:
            for u in updates(offset):
                offset=u['update_id']+1
                m=u.get('message',{})
                if authorized(m,owner) and m.get('text','').strip():
                    try: reply=handle(m['text'].strip())
                    except HTTPError as e: reply=f'Ollama HTTP {e.code}. Проверь модель и доступную память.'
                    except Exception: reply='Команда не выполнена. Проверь /status и /serve или графическую сессию для блокировки.'
                    send(reply)
        except HTTPError as e:
            if e.code in (401,409): sys.exit('Проверь токен и второй экземпляр бота.')
            time.sleep(5)
        except Exception:
            print('Связь прервалась. Повтор через 5 секунд.')
            time.sleep(5)
if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: pass
    except HTTPError as e: sys.exit('Telegram HTTP '+str(e.code)+(' — закрой вторую копию или проверь webhook.' if e.code==409 else ' — проверь доступность Telegram.'))
    except PermissionError: sys.exit('Нет прав на настройки в '+str(home))
    except OSError as e: sys.exit('Проверь сеть и доступ к api.telegram.org. Код ошибки '+type(e).__name__)
    except Exception as e: sys.exit('Ошибка запуска '+type(e).__name__+'. Не публикуй токен.')
