import re
import json
import aiohttp
import asyncio
from datetime import datetime
from playwright.sync_api import sync_playwright

# ⭐️ 项目主页：https://github.com/MegaWall3/wzry-sharecode-searcher
# ⭐️ 如果你觉得本项目有用，请点击访问项目主页在右上角点上一个star，支持作者！

regex = re.compile(r"王者荣耀[^'&/\\\s]*?【[^']+?】[^'!！&/\\\s]+?[!！]") # 匹配多种口令

async def fetch_recently(session):
    state = {'last_id': 0, 'failure_count': 0}  # 引用传递可变对象

    url = "https://kohcamp.qq.com/bbs/getpostlist"
    data = {"bbsId": "46","page": 1,"type": "1"}
    async with session.post(url,json=data) as response:
        result = await response.json()
        if recent := result.get('data'):
            max_moment = max(recent['list'], key=lambda x: int(x['momentId']))
            post_id = int(max_moment['momentId']) - 200
            while True:
                if state['failure_count'] >= 10:
                    post_id = state['last_id']
                    print(f'\r已经是最新结果',end="")
                    await asyncio.sleep(1) # 回退等待间隔
                else:
                    post_id += 1
                    await asyncio.sleep(0.01) # 让出事件循环控制权
                asyncio.create_task(fetch_detail(session, post_id, state))
        else:
            print(result['returnMsg'])

async def fetch_detail(session, post_id, state):
    url = 'https://ssl.kohsocialapp.qq.com:10001/game/detailinfobbs'
    data = {'gameId': '20001', 'cSystem': 'ios', 'h5Get': '1', 'msdkToken': '', 'mGameId': '0'}
    async with session.post(url, data=data | {'iInfoId': str(post_id)}) as response:
        result = (await response.json())['data']
        if result:
            print(f'\r{post_id}', end="")
            if state['last_id'] != post_id:
                state['last_id'] = max(post_id, state['last_id'])
                if target := regex.findall(str(result)):
                    print(f'\r{datetime.fromtimestamp(result['dtReleaseTime']//1000).strftime('%Y-%m-%d %H:%M:%S')} {colored(target[0])}')
            state['failure_count'] = 0 # 清零失败计数器
        else:
            state['failure_count'] += 1

def colored(target): # 颜色包装器
    if "河灯" in target:
        color_code = "\033[31m" if "高级" in target else "\033[33m" if "中级" in target else "\033[32m"
    else:
        match = re.findall(r'\d{3}', target)
        num = int(match[-1]) if match else 0
        color_code = "\033[31m" if num > 800 else "\033[33m" if num > 600 else "\033[32m"
    return f"{color_code}{target}\033[0m"

def dialog_login():
    with sync_playwright() as playwright:
        with playwright.webkit.launch(headless=False) as browser:
            with browser.new_context() as context:
                page = context.new_page()

                page.goto("https://yingdi.qq.com/creation/login")
                page.wait_for_url("https://yingdi.qq.com/creation/home",wait_until="load")
                page.goto("https://yingdi.qq.com/#/circle?bbsId=46",wait_until="networkidle")

                login_info = page.evaluate('localStorage.getItem("loginInfo")')
                login_info = json.loads(login_info if login_info else '{}')

                return login_info.get("session",[])

async def async_main(headers):
    print("⭐️ 项目主页：https://github.com/MegaWall3/wzry-sharecode-searcher\n⭐️ 如果你觉得本项目有用，请点击访问项目主页在右上角点上一个star，支持作者！\n")
    async with aiohttp.ClientSession(headers=headers, connector=aiohttp.TCPConnector(limit=8)) as session:
        await fetch_recently(session)

if __name__ == '__main__':
    headers = {'User-Agent': 'SmobaHelper/9.0.0(iPhone;iOS18.1;Scale/3.00)'}
    headers.update(dialog_login())
    asyncio.run(async_main(headers))