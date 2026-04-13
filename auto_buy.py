"""
智谱 GLM Coding Pro Plan 自动抢购脚本
- 注入穿透脚本功能（解锁按钮禁用、售罄状态）
- 自动点击指定套餐的特惠订阅
- 检测并处理"人数较多"弹窗，自动重试
"""

import asyncio
import argparse
from datetime import datetime
from playwright.async_api import async_playwright

# 配置
TARGET_URL = "https://bigmodel.cn/glm-coding"
RETRY_TEXT = "当前购买人数较多，请稍后重试"
START_HOUR = 10
START_MINUTE = 0

# 套餐映射
PERIOD_MAP = {
    '1': '连续包月',
    '2': '连续包季',
    '3': '连续包年'
}

PLAN_MAP = {
    '1': 'Lite',
    '2': 'Pro',
    '3': 'Max',
    'lite': 'Lite',
    'pro': 'Pro',
    'max': 'Max'
}


class GLMAutoBuyer:
    def __init__(self, period='1', plan='pro'):
        self.browser = None
        self.context = None
        self.page = None
        self.period = PERIOD_MAP.get(period, '连续包月')
        self.plan = PLAN_MAP.get(plan.lower(), 'Pro')

        # 穿透脚本 - 在页面加载前注入
        self.penetration_script = """
        (function() {
            'use strict';
            console.log('[穿透模块] 初始化...');

            // 劫持 JSON.parse 篡改初始数据
            const originalJSONParse = JSON.parse;
            JSON.parse = function(text, reviver) {
                let result = originalJSONParse(text, reviver);
                function deepModify(obj) {
                    if (!obj || typeof obj !== 'object') return;
                    if (obj.isSoldOut === true) obj.isSoldOut = false;
                    if (obj.soldOut === true) obj.soldOut = false;
                    if (obj.stock === 0) obj.stock = 999;
                    if (obj.disabled === true && (obj.price !== undefined || obj.productId || obj.title || (obj.name && obj.name.includes('套餐')))) {
                        obj.disabled = false;
                    }
                    if (obj.canBuy === false) obj.canBuy = true;
                    if (obj.isLimit === true) obj.isLimit = false;
                    if (obj.status !== 1) obj.status = 1;
                    if (obj.buttonDisabled === true) obj.buttonDisabled = false;
                    if (obj.enable === false) obj.enable = true;
                    for (let key in obj) {
                        if (obj[key] && typeof obj[key] === 'object') {
                            deepModify(obj[key]);
                        }
                    }
                }
                try { deepModify(result); } catch (e) {}
                return result;
            };

            // 劫持 Fetch 篡改接口响应
            const originalFetch = window.fetch;
            window.fetch = async function(...args) {
                const response = await originalFetch.apply(this, args);
                const contentType = response.headers.get('content-type') || '';
                if (contentType.includes('application/json')) {
                    const clone = response.clone();
                    try {
                        let text = await clone.text();
                        if (text.includes('"isSoldOut":true') || text.includes('"disabled":true') ||
                            text.includes('"soldOut":true') || text.includes('"stock":0')) {
                            text = text
                                .replace(/"isSoldOut":true/g, '"isSoldOut":false')
                                .replace(/"disabled":true/g, '"disabled":false')
                                .replace(/"soldOut":true/g, '"soldOut":false')
                                .replace(/"stock":0/g, '"stock":999')
                                .replace(/"canBuy":false/g, '"canBuy":true')
                                .replace(/"isLimit":true/g, '"isLimit":false')
                                .replace(/"buttonDisabled":true/g, '"buttonDisabled":false');
                            return new Response(text, {
                                status: response.status,
                                statusText: response.statusText,
                                headers: response.headers
                            });
                        }
                    } catch (e) {}
                }
                return response;
            };

            // DOM解锁函数 - 修改所有售罄按钮为可点击
            window.__forceUnlockButtons = function() {
                // 遍历页面所有按钮，找到包含"售罄"的
                document.querySelectorAll('button').forEach(button => {
                    if (button.textContent.includes('售罄')) {
                        button.textContent = '特惠订阅';
                        button.disabled = false;
                        button.removeAttribute('disabled');
                        button.classList.remove('is-disabled', 'disabled');
                        button.setAttribute('data-old-disabled', 'false');
                        button.style.pointerEvents = 'auto';
                        button.style.opacity = '1';
                        button.style.cursor = 'pointer';
                        button.style.display = '';
                        button.style.visibility = 'visible';
                    }
                });
            };

            console.log('[穿透模块] 注入完成');
        })();
        """

    async def init(self):
        """初始化浏览器"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=Automation',
                '--disable-infobars',
                '--no-sandbox',
            ]
        )
        self.context = await self.browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        self.page = await self.context.new_page()

        # 注入穿透脚本
        await self.page.add_init_script(self.penetration_script)

    async def login(self):
        """登录流程"""
        print("[*] 正在打开登录页面...")
        await self.page.goto(TARGET_URL, wait_until='networkidle', timeout=60000)

        print("[*] 请在浏览器中手动登录...")
        print("[*] 登录完成后按 Enter 继续，或等待自动检测登录状态...")

        async def wait_for_avatar():
            try:
                await self.page.wait_for_selector('.avatar', timeout=120000)
                return 'avatar'
            except Exception:
                return None

        loop = asyncio.get_event_loop()
        avatar_task = asyncio.create_task(wait_for_avatar())
        enter_future = loop.run_in_executor(None, input, "")

        done, pending = await asyncio.wait(
            [avatar_task, enter_future],
            return_when=asyncio.FIRST_COMPLETED
        )

        for task in pending:
            task.cancel()

        avatar_result = avatar_task.result() if avatar_task in done else None

        if avatar_result == 'avatar':
            print("[+] 已检测到登录状态")
        else:
            print("[*] 用户手动确认登录完成")

    async def unlock_buttons(self):
        """DOM层面强制解锁按钮"""
        await self.page.evaluate("""
            () => {
                window.__forceUnlockButtons && window.__forceUnlockButtons();
            }
        """)

    async def switch_period(self):
        """切换套餐周期"""
        try:
            tabs = await self.page.query_selector_all('.switch-tab-item')
            for tab in tabs:
                text = await tab.text_content()
                if self.period in text:
                    classes = await tab.get_attribute('class')
                    if 'active' not in classes:
                        await tab.click()
                        print(f"[+] 已切换到{self.period}")
                    else:
                        print(f"[*] 已在{self.period}")
                    await self.page.wait_for_timeout(200)
                    return True
            print(f"[!] 未找到{self.period}选项")
            return False
        except Exception as e:
            print(f"[!] 切换{self.period}失败: {e}")
            return False

    async def click_subscribe(self):
        """点击指定套餐的特惠订阅按钮"""
        try:
            # 先执行解锁（会把售罄按钮改成特惠订阅）
            await self.unlock_buttons()

            # 等待DOM更新
            await self.page.wait_for_timeout(200)

            # 直接找到所有"特惠订阅"按钮
            all_buttons = await self.page.query_selector_all('button')
            target_buttons = []
            for btn in all_buttons:
                text = await btn.text_content()
                if '特惠订阅' in text:
                    target_buttons.append(btn)

            # 根据选择的套餐确定是第几个按钮
            plan_index = {'Lite': 0, 'Pro': 1, 'Max': 2}
            idx = plan_index.get(self.plan, 0)

            if idx < len(target_buttons):
                btn = target_buttons[idx]
                is_disabled = await btn.get_attribute('disabled')
                if is_disabled is None:
                    await btn.click()
                    print(f"[+] 已点击{self.plan}{self.period}特惠订阅按钮")
                    return True
                else:
                    print(f"[*] {self.plan}按钮仍被禁用，强制点击")
                    await self.page.evaluate("(b) => b.click()", btn)
                    return True

            print(f"[!] 未找到{self.plan}的特惠订阅按钮")
            return False
        except Exception as e:
            print(f"[!] 点击按钮失败: {e}")
            return False

    async def check_retry_dialog(self) -> bool:
        """检查并处理重试弹窗，返回是否处理了弹窗"""
        try:
            dialogs = await self.page.query_selector_all('.el-dialog')
            for dialog in dialogs:
                content = await dialog.text_content()
                if RETRY_TEXT in content:
                    print("[!] 检测到'人数较多'弹窗，正在关闭...")
                    close_btn = await dialog.query_selector('.el-dialog__close')
                    if close_btn:
                        await close_btn.click()
                        return True
                    await self.page.keyboard.press('Escape')
                    return True
            return False
        except Exception:
            return False

    async def run(self, test_mode=False):
        """主运行流程"""
        await self.init()
        await self.login()

        print(f"[*] 目标: {self.plan} - {self.period}")

        if test_mode:
            print("[*] TEST MODE: 立即开始抢购测试...")
        else:
            print(f"[*] 等待10:00准时开始抢购...")

        retry_count = 0
        while True:
            try:
                # 非测试模式下，等待10点
                if not test_mode:
                    now = datetime.now()
                    target = now.replace(hour=START_HOUR, minute=START_MINUTE, second=0, microsecond=0)
                    if now < target:
                        wait_seconds = (target - now).total_seconds()
                        if wait_seconds > 60:
                            print(f"[*] 距离10:00还有 {int(wait_seconds/60)} 分钟...")
                        await self.page.wait_for_timeout(min(wait_seconds * 1000, 10000))
                        continue

                self.unlock_buttons()

                if await self.check_retry_dialog():
                    retry_count += 1
                    print(f"[*] 关闭弹窗，重试次数: {retry_count}")
                    await self.page.wait_for_timeout(300)
                    continue

                await self.switch_period()

                clicked = await self.click_subscribe()
                if clicked:
                    retry_count = 0

                await self.page.wait_for_timeout(200)

            except Exception as e:
                print(f"[!] 循环异常: {e}")
                await self.page.wait_for_timeout(3000)


async def main():
    print("=" * 50)
    print("智谱 GLM Coding Pro 自动抢购脚本")
    print("=" * 50)

    # 选择套餐周期
    print("\n请选择套餐周期:")
    print("  1 - 连续包月")
    print("  2 - 连续包季")
    print("  3 - 连续包年")
    period = input("请输入 (1/2/3) [默认1]: ").strip() or '1'

    # 选择套餐类型
    print("\n请选择套餐类型:")
    print("  1/lite - Lite")
    print("  2/pro  - Pro (最受欢迎)")
    print("  3/max  - Max")
    plan = input("请输入 (1/2/3 或 lite/pro/max) [默认2-pro]: ").strip().lower() or '2'
    if plan not in PLAN_MAP:
        print(f"[!] 无效的套餐类型 '{plan}'，使用默认值 pro")
        plan = '2'

    parser = argparse.ArgumentParser(description='智谱 GLM Coding Pro 自动抢购脚本')
    parser.add_argument('--test', '-t', action='store_true', help='测试模式 - 立即开始，不等待10点')
    parser.add_argument('--period', '-p', default=period, help='套餐周期 (1=连续包月, 2=连续包季, 3=连续包年)')
    parser.add_argument('--plan', default=plan, help='套餐类型 (lite/pro/max)')
    args = parser.parse_args()

    buyer = GLMAutoBuyer(period=args.period, plan=args.plan)
    try:
        await buyer.run(test_mode=args.test)
    except KeyboardInterrupt:
        print("\n[*] 用户中断，退出...")
    finally:
        if buyer.browser:
            await buyer.browser.close()


if __name__ == "__main__":
    asyncio.run(main())
