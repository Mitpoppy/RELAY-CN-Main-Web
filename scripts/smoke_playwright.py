import asyncio
import json
import re
import socket
import threading
import time
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import ProxyHandler, build_opener

from playwright.async_api import TimeoutError as PlaywrightTimeoutError, async_playwright


ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = ROOT / "dist"
OUT_DIR = ROOT / ".codex-run" / "smoke-playwright"
HOST = "127.0.0.1"
PREFERRED_PORT = 4177
PORT = PREFERRED_PORT
BASE_URL = f"http://{HOST}:{PORT}"
HERO_LINE_ZH = "面向 Rusted Warfare 社区的联机服务与资源门户"
HERO_LINE_EN = "A service and resource portal for the Rusted Warfare community."
HOME_HEADING_ZH = f"RELAY-CN {HERO_LINE_ZH}"
HOME_HEADING_EN = f"RELAY-CN {HERO_LINE_EN}"
META_DESCRIPTION_ZH = "围绕 Rusted Warfare 联机、服务器和社区资源，提供长期维护的服务入口与基础设施支持。"
META_DESCRIPTION_EN = "A maintained service and infrastructure portal for Rusted Warfare multiplayer, servers, community resources, and public projects."
MIN_TEXT_CONTRAST_RATIO = 4.5
TOUCH_TARGET_EPSILON_PX = 0.01
NEW_WINDOW_LABEL_TOKENS = ("新窗口打开", "opens in a new window")
PAGE_DESCRIPTIONS_ZH = {
    "/": META_DESCRIPTION_ZH,
    "/About": "了解 RELAY-CN 的维护团队、节点部署、服务范围与面向 Rusted Warfare 社区的长期运营目标。",
    "/FriendlyLinks": "集中访问 RELAY-CN 公开项目、地图资源站、接入文档与社区合作资源。",
    "/Tos": "阅读 RELAY-CN 服务条款，了解用户责任、使用限制、隐私说明、服务终止与争议处理规则。",
    "/missing-route": "当前地址不存在或已移动，可返回 RELAY-CN 首页继续浏览联机服务、服务器与社区资源。",
}
PAGE_DESCRIPTIONS_EN = {
    "/": META_DESCRIPTION_EN,
    "/About": "Learn about RELAY-CN maintainers, node coverage, service scope, and long-term operations for the Rusted Warfare community.",
    "/FriendlyLinks": "Access RELAY-CN public projects, map resources, documentation, and community partner links from one directory.",
    "/Tos": "Read RELAY-CN terms covering user responsibilities, usage restrictions, privacy notes, service termination, and dispute handling.",
    "/missing-route": "This address does not exist or has moved. Return to RELAY-CN to continue browsing services and community resources.",
}
PAGE_TITLES_ZH = {
    "/": "RELAY-CN",
    "/About": "关于我们 - RELAY-CN",
    "/FriendlyLinks": "合作资源 - RELAY-CN",
    "/Tos": "用户服务条款 - RELAY-CN",
    "/missing-route": "没有找到这个页面 - RELAY-CN",
}
SUBPAGE_PANEL_LABELS_ZH = {
    "/About": "服务摘要",
    "/Tos": "条款摘要",
}
PAGE_TITLE_ABOUT_EN = "About - RELAY-CN"
SUBPAGE_PANEL_LABEL_ABOUT_EN = "SERVICE SUMMARY"
HOME_METRIC_VALUES_EN = [
    "200+M sessions",
    "12+M UpList submissions",
    "30+M room sessions",
]
CONSOLE_URL = "https://dash.rw.der.kim"
DOCS_URL = "https://www.yuque.com/derdct/relay-cn/join"
HOME_CTA_LABELS_ZH = {
    "console": "进入控制台",
    "docs": "查看接入文档",
    "new_window": "新窗口打开",
    "console_accessible": "进入控制台，打开 RELAY-CN 控制台，新窗口打开",
    "docs_accessible": "查看接入文档，阅读 RELAY 接入说明与准备，新窗口打开",
}
HOME_CTA_LABELS_EN = {
    "console": "Open Console",
    "docs": "Read Access Docs",
    "new_window": "opens in a new window",
    "console_accessible": "Open Console, Open the RELAY-CN console, opens in a new window",
    "docs_accessible": "Read Access Docs, Read RELAY access instructions and preparation, opens in a new window",
}
HOME_METRIC_NOTES_ZH = [
    "覆盖玩家访问、连接与联机场景",
    "来自社区列表与房间发现请求",
    "覆盖联机大厅与房间会话记录",
]
HOME_METRIC_NOTES_EN = [
    "Across player access, routing, and multiplayer use",
    "From community listing and room discovery requests",
    "Across lobbies and room session records",
]
HOME_NODE_LABELS_ZH = ["成都", "北京", "镇江", "绍兴", "广州", "香港"]
HOME_NODE_LABELS_EN = ["Chengdu", "Beijing", "Zhenjiang", "Shaoxing", "Guangzhou", "Hong Kong"]
ABOUT_METRIC_VALUES_EN = ["2021", "8+", "200M+"]
FOOTER_META_ZH = {
    "qq": "腾讯 QQ：1346535085",
    "version": "版本 2026.05",
}
FOOTER_META_EN = {
    "qq": "Tencent QQ: 1346535085",
    "version": "VER. 2026.05",
}
APP_READY_SELECTOR = "#app > div"
DIRECT_HTTP_OPENER = build_opener(ProxyHandler({}))


def assert_port_free():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        if sock.connect_ex((HOST, PORT)) == 0:
            raise RuntimeError(f"preview port is already in use: {BASE_URL}")


def wait_for_preview(timeout_seconds=20):
    deadline = time.time() + timeout_seconds
    last_error = None
    while time.time() < deadline:
        try:
            with DIRECT_HTTP_OPENER.open(BASE_URL, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception as exc:
            last_error = exc
            time.sleep(0.25)
    raise RuntimeError(f"preview server did not start: {last_error}")


class SpaStaticHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        requested_path = urlparse(self.path).path
        requested_file = DIST_DIR / requested_path.lstrip("/")
        if requested_path != "/" and not requested_file.is_file() and not Path(requested_path).suffix:
            self.path = "/index.html"
        return super().send_head()

    def log_message(self, *_args):
        return


class PreviewServer(ThreadingHTTPServer):
    """容纳浏览器并发资源连接，避免默认五个等待连接导致本地随机拒绝请求。"""

    request_queue_size = socket.SOMAXCONN


def start_preview_server():
    global PORT, BASE_URL

    handler = partial(SpaStaticHandler, directory=str(DIST_DIR))
    try:
        server = PreviewServer((HOST, PREFERRED_PORT), handler)
    except OSError:
        # 本机代理或系统保留端口可能占用默认端口，回退到系统分配的可用端口。
        server = PreviewServer((HOST, 0), handler)

    PORT = server.server_address[1]
    BASE_URL = f"http://{HOST}:{PORT}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def stop_preview(server):
    server.shutdown()
    server.server_close()


def attach_page_observers(page, console_messages, failed_requests):
    page.on(
        "console",
        lambda msg: console_messages.append({
            "type": msg.type,
            "text": msg.text,
            "location": msg.location,
        }),
    )
    page.on("pageerror", lambda err: console_messages.append({"type": "pageerror", "text": str(err)}))
    page.on("requestfailed", lambda req: failed_requests.append({"url": req.url, "method": req.method}))


async def goto_app_page(page, path):
    await page.goto(f"{BASE_URL}{path}", wait_until="load", timeout=30_000)
    await page.locator(APP_READY_SELECTOR).wait_for(timeout=5_000)
    if path == "/":
        # 快速切页或关闭上下文会取消尚在传输的标识；先解码，资源损坏仍会报错。
        await page.locator(".provider-ticker img").evaluate_all(
            "images => Promise.all(images.map(image => { image.loading = 'eager'; return image.decode(); }))"
        )


async def wait_for_app_url(page, path):
    await page.wait_for_url(f"{BASE_URL}{path}", wait_until="load", timeout=30_000)
    await page.locator(APP_READY_SELECTOR).wait_for(timeout=5_000)


async def wait_for_reveal_settle(page, timeout=4_000):
    """等滚动入场动画播完再量几何尺寸，避免把动画位移当成布局差异。"""
    try:
        await page.wait_for_function(
            "() => !document.querySelector('.reveal-in')",
            timeout=timeout,
        )
    except PlaywrightTimeoutError:
        pass


async def audit_page(browser, path, name, viewport):
    page = await browser.new_page(viewport=viewport)
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, path)
    await wait_for_reveal_settle(page)
    await assert_page_title(page, PAGE_TITLES_ZH[path], name)
    await assert_meta_description(page, PAGE_DESCRIPTIONS_ZH[path], name)
    if path == "/FriendlyLinks":
        resource_card = page.locator('main a[target="_blank"]').first
        await resource_card.hover()
        await wait_for_reveal_settle(page)
        await resource_card.evaluate(
            "node => Promise.all(node.getAnimations().map(animation => animation.finished))"
        )
        assert await resource_card.evaluate(
            "node => new DOMMatrixReadOnly(getComputedStyle(node).transform).m42 < 0"
        ), f"{name}: resource card hover must move upward"
        await page.mouse.move(0, 0)
        await resource_card.evaluate(
            "node => Promise.all(node.getAnimations().map(animation => animation.finished))"
        )
    if path == "/":
        await assert_home_heading_name(page, HOME_HEADING_ZH, name)
        await assert_map_semantics(page, HOME_NODE_LABELS_ZH, name)
        await assert_home_ctas(
            page,
            HOME_CTA_LABELS_ZH,
            "stacked" if viewport["width"] <= 639 else "row",
            name,
            expected_hero_min_height=640 if viewport["width"] >= 992 else None,
        )
        await assert_home_metric_notes(page, HOME_METRIC_NOTES_ZH, name)
        await assert_coverage_cities(page, HOME_NODE_LABELS_ZH, name)
        if name == "home-desktop":
            await assert_provider_ticker_moves(page, name)
        if name == "home-mobile":
            await assert_mobile_resource_link_layout(page, name)
            await assert_min_target_size(page.locator("footer a, footer button"), "footer-touch-targets")
    if path in SUBPAGE_PANEL_LABELS_ZH:
        await assert_subpage_panel_label(page, SUBPAGE_PANEL_LABELS_ZH[path], name)
    if path == "/About":
        layout = await page.locator(".about-principles").evaluate(
            """(node) => ({
              grid: node.getBoundingClientRect().toJSON(),
              cards: [...node.children].map((card) => card.getBoundingClientRect().toJSON()),
            })"""
        )
        cards = layout["cards"]
        assert len(cards) == 3, f"{name}: expected three principles: {layout}"
        if viewport["width"] >= 992:
            assert max(card["top"] for card in cards) - min(card["top"] for card in cards) < 1, (
                f"{name}: desktop principles should share one row: {layout}"
            )
            assert max(card["width"] for card in cards) - min(card["width"] for card in cards) < 1, (
                f"{name}: desktop principles should have equal widths: {layout}"
            )
            assert abs(cards[-1]["right"] - layout["grid"]["right"]) < 1, (
                f"{name}: principles should fill the row without an empty column: {layout}"
            )
        else:
            assert all(abs(card["width"] - layout["grid"]["width"]) < 1 for card in cards), (
                f"{name}: mobile principles should use full-width rows: {layout}"
            )
    await assert_footer_metadata(page, FOOTER_META_ZH, name)
    initial_metrics = await collect_page_metrics(page)
    # 全页截图不会触发离屏观察器；先真实滚动，确认内容可见后再取图。
    for item in await page.locator(".reveal-pending").element_handles():
        await item.scroll_into_view_if_needed()
        await page.wait_for_function(
            "node => getComputedStyle(node).opacity === '1' && !node.classList.contains('reveal-pending')",
            arg=item,
        )
    await page.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
    await page.wait_for_function("() => !document.querySelector('.reveal-pending, .reveal-in')")
    # 单行副标题按行高判定；scrollHeight 还会计入字形越过行框的像素。
    await page.wait_for_function("""() => {
        const subtitle = document.querySelector('.brand-subtitle');
        return !subtitle || (!subtitle.classList.contains('brand-subtitle--compact')
            && getComputedStyle(subtitle).opacity === '1'
            && subtitle.getBoundingClientRect().height >= parseFloat(getComputedStyle(subtitle).lineHeight)
            && subtitle.getAnimations().length === 0);
    }""")
    if path == "/":
        await page.wait_for_function("""() =>
            document.querySelector('.typing-text').textContent.trim()
                === document.querySelector('.typing-reserve').textContent.trim()
        """)
    await page.screenshot(path=str(OUT_DIR / f"{name}.png"), full_page=True)
    final_metrics = await collect_page_metrics(page)
    await page.close()
    return {
        "name": name,
        "path": path,
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": final_metrics,
        "metricSnapshots": {
            "initial": initial_metrics,
            "afterScreenshot": final_metrics,
        },
    }


async def audit_mobile_navigation(browser):
    page = await browser.new_page(viewport={"width": 390, "height": 900})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, "/")
    menu_button = page.locator('button[aria-controls="header-nav"]')
    assert await menu_button.get_attribute("aria-label") == "展开导航", "mobile-nav: closed menu label mismatch"
    await menu_button.click()
    assert await menu_button.get_attribute("aria-label") == "收起导航", "mobile-nav: open menu label mismatch"
    header_filter = await page.locator(".navbar-shell").evaluate("node => getComputedStyle(node).backdropFilter")
    assert "blur(" in header_filter and "saturate(1.25)" in header_filter, (
        f"mobile-nav: header blur must resolve to valid CSS: {header_filter}"
    )
    await page.locator('#header-nav a[href="/About"]').click()
    await wait_for_app_url(page, "/About")

    await menu_button.click()
    assert await menu_button.get_attribute("aria-label") == "收起导航", "mobile-nav: reopened menu label mismatch"
    # 移动端资源菜单是折叠态，必须先展开后才能访问服务条款。
    resources_button = page.get_by_role("button", name="资源")
    resources_menu_id = await resources_button.get_attribute("aria-controls")
    assert resources_menu_id == "header-nav-dropdown-0", "mobile-nav: resources menu should be controlled by its button"
    assert await resources_button.get_attribute("aria-haspopup") == "true", "mobile-nav: resources menu should advertise popup behavior"
    resources_menu = page.locator(f"#{resources_menu_id}")
    assert await resources_menu.is_hidden(), "mobile-nav: resources menu should start hidden"
    await resources_button.click()
    assert await resources_button.get_attribute("aria-expanded") == "true", "mobile-nav: resources menu should expand"
    assert await resources_menu.is_visible(), "mobile-nav: resources menu should be visible after expand"
    await page.locator('#header-nav a[href="/Tos"]').click()
    await wait_for_app_url(page, "/Tos")

    # 保存展开后的稳定画面，避免把切页时的关闭过渡帧误认为菜单透字。
    await menu_button.click()
    await page.wait_for_function(
        "getComputedStyle(document.querySelector('#header-nav')).opacity === '1'"
    )
    await page.locator("#header-nav").evaluate(
        "node => Promise.all(node.getAnimations({ subtree: true }).map(animation => animation.finished))"
    )
    await wait_for_reveal_settle(page)
    # 真实像素对比：只隐藏下方正文，菜单画面应完全不变，避免计算样式通过但正文仍透出。
    panel = page.locator("#header-nav")
    bounds = await panel.bounding_box()
    # 排除圆角之外本应透明的边缘，只比较承载文字的面板内部。
    clip = {"x": bounds["x"] + 12, "y": bounds["y"] + 12,
            "width": bounds["width"] - 24, "height": bounds["height"] - 24}
    panel_image = await page.screenshot(clip=clip)
    main = page.locator("#main-content")
    original_visibility = await main.evaluate("node => node.style.visibility")
    try:
        await main.evaluate("node => { node.style.visibility = 'hidden'; }")
        assert await page.screenshot(clip=clip) == panel_image, "mobile-nav: page text shows through the menu surface"
    finally:
        await main.evaluate("(node, value) => { node.style.visibility = value; }", original_visibility)
    await page.set_viewport_size({"width": 1440, "height": 900})
    await page.wait_for_function(
        "document.querySelector('button[aria-controls=header-nav]').getAttribute('aria-expanded') === 'false'"
    )
    assert await panel.evaluate("node => getComputedStyle(node).backdropFilter") == "none", (
        "desktop-nav: navigation must not add a second backdrop filter over the header"
    )
    await page.set_viewport_size({"width": 390, "height": 900})
    await menu_button.click()
    await page.wait_for_function("getComputedStyle(document.querySelector('#header-nav')).opacity === '1'")
    await panel.evaluate("node => Promise.all(node.getAnimations({ subtree: true }).map(animation => animation.finished))")
    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "mobile-navigation.png"), full_page=True)
    await page.close()
    return {
        "name": "mobile-navigation",
        "path": "/Tos",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_navigation_in_place(browser, action):
    page = await browser.new_page(viewport={"width": 390, "height": 900})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)
    path = "/Tos" if action == "current-submenu" else "/About"
    await goto_app_page(page, path)
    menu_button = page.locator('button[aria-controls="header-nav"]')
    await menu_button.click()
    if action == "language":
        target = page.get_by_role("button", name="语言", exact=True)
    else:
        if action == "current-submenu":
            await page.get_by_role("button", name="资源", exact=True).click()
        target = page.locator(f'#header-nav a[href="{path}"]')
    await target.focus()
    await page.keyboard.press("Enter")
    await page.locator("#header-nav").wait_for(state="hidden")
    assert await menu_button.get_attribute("aria-expanded") == "false"
    assert await menu_button.evaluate("(node) => document.activeElement === node"), (
        f"nav-in-place-{action}: closing the menu should restore focus to its visible trigger"
    )
    if action == "language":
        assert await page.locator("html").get_attribute("lang") == "en"
    metrics = await collect_page_metrics(page)
    await page.close()
    return {
        "name": f"nav-in-place-{action}",
        "path": path,
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_navigation_dismissal(browser):
    page = await browser.new_page(viewport={"width": 1440, "height": 1000})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, "/")
    resources_button = page.get_by_role("button", name="资源")
    resources_menu_id = await resources_button.get_attribute("aria-controls")
    assert await resources_button.get_attribute("aria-haspopup") == "true", "nav-dismissal: resources menu should advertise popup behavior"
    resources_menu = page.locator(f"#{resources_menu_id}")
    await resources_button.click()
    assert await resources_button.get_attribute("aria-expanded") == "true", "nav-dismissal: resources menu should expand"
    assert await resources_menu.is_visible(), "nav-dismissal: resources menu should be visible after expand"
    await page.mouse.click(80, 360)
    assert await resources_button.get_attribute("aria-expanded") == "false", "nav-dismissal: outside click should collapse resources menu"
    assert await resources_menu.is_hidden(), "nav-dismissal: resources menu should hide after outside click"

    await resources_button.click()
    desktop_child = page.locator('#header-nav a[href="/Tos"]')
    await desktop_child.focus()
    await page.keyboard.press("Escape")
    assert await resources_button.get_attribute("aria-expanded") == "false"
    assert await resources_button.evaluate("(node) => document.activeElement === node"), (
        "nav-dismissal: Escape should restore dropdown focus"
    )

    mobile_page = await browser.new_page(viewport={"width": 390, "height": 900})
    attach_page_observers(mobile_page, console_messages, failed_requests)
    await goto_app_page(mobile_page, "/")
    menu_button = mobile_page.locator('button[aria-controls="header-nav"]')
    header_nav = mobile_page.locator("#header-nav")
    await menu_button.click()
    assert await menu_button.get_attribute("aria-expanded") == "true", "nav-dismissal: mobile menu should expand"
    assert await header_nav.is_visible(), "nav-dismissal: mobile menu should be visible after expand"
    await mobile_page.mouse.click(12, 860)
    assert await menu_button.get_attribute("aria-expanded") == "false", "nav-dismissal: outside click should collapse mobile menu"
    # 移动端菜单有约 240ms 的收起动画，visibility 在动画结束后才切换。
    await header_nav.wait_for(state="hidden")
    assert not await header_nav.is_visible(), "nav-dismissal: mobile menu should hide after outside click"

    await menu_button.click()
    mobile_link = mobile_page.locator('#header-nav a[href="/About"]')
    await mobile_link.focus()
    await mobile_page.keyboard.press("Escape")
    assert await menu_button.get_attribute("aria-expanded") == "false"
    assert await menu_button.evaluate("(node) => document.activeElement === node"), (
        "nav-dismissal: Escape should restore menu focus"
    )

    await menu_button.click()
    mobile_resources_button = mobile_page.locator('button[aria-controls="header-nav-dropdown-0"]')
    await mobile_resources_button.click()
    mobile_child = mobile_page.locator('#header-nav a[href="/Tos"]')
    await mobile_child.focus()
    await mobile_page.keyboard.press("Escape")
    assert await menu_button.get_attribute("aria-expanded") == "false"
    assert await menu_button.evaluate("(node) => document.activeElement === node"), (
        "nav-dismissal: Escape from an open mobile submenu should restore menu-button focus"
    )

    # 历史导航不经过链接点击处理器，也必须收起主菜单和子菜单。
    await menu_button.click()
    await mobile_page.locator('#header-nav a[href="/About"]').click()
    await wait_for_app_url(mobile_page, "/About")
    await menu_button.click()
    await mobile_resources_button.click()
    await mobile_page.go_back()
    await wait_for_app_url(mobile_page, "/")
    await header_nav.wait_for(state="hidden")
    assert not await header_nav.is_visible(), "nav-dismissal: browser back should hide the mobile menu"
    assert await menu_button.get_attribute("aria-expanded") == "false"
    assert await mobile_resources_button.get_attribute("aria-expanded") == "false"

    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "navigation-dismissal-desktop.png"), full_page=True)
    await mobile_page.screenshot(path=str(OUT_DIR / "navigation-dismissal-mobile.png"), full_page=True)
    await page.close()
    await mobile_page.close()
    return {
        "name": "navigation-dismissal",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_desktop_dropdown_current(browser):
    page = await browser.new_page(viewport={"width": 1440, "height": 1000})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, "/Tos")
    resources_button = page.get_by_role("button", name="资源")
    visible_current_items = await page.locator("nav [aria-current]").evaluate_all(
        """(nodes) => nodes
          .filter((node) => {
            const box = node.getBoundingClientRect();
            const style = getComputedStyle(node);
            return box.width > 0 && box.height > 0 && style.display !== "none" && style.visibility !== "hidden";
          })
          .map((node) => ({
            text: node.textContent.trim(),
            ariaCurrent: node.getAttribute("aria-current"),
          }))"""
    )
    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "desktop-dropdown-current.png"), full_page=True)

    assert await resources_button.get_attribute("aria-current") == "true", "dropdown-current: resources parent should expose current state"
    assert any(
        item["ariaCurrent"] == "true" and "资源" in item["text"]
        for item in visible_current_items
    ), f"dropdown-current: active dropdown parent should be visible: {visible_current_items}"
    await resources_button.click()
    await page.locator('#header-nav a[href="/Tos"]').focus()
    await page.keyboard.press("Enter")
    assert await resources_button.get_attribute("aria-expanded") == "false"
    assert await resources_button.evaluate("(node) => document.activeElement === node"), (
        "dropdown-current: duplicate navigation should restore focus to the visible dropdown trigger"
    )
    await page.close()
    return {
        "name": "desktop-dropdown-current",
        "path": "/Tos",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_navigation_breakpoints(browser):
    cases = ((390, True), (768, True), (1023, True), (1024, False), (1440, False))
    console_messages = []
    failed_requests = []
    snapshots = []
    metrics = None
    for width, expects_mobile in cases:
        page = await browser.new_page(viewport={"width": width, "height": 900})
        attach_page_observers(page, console_messages, failed_requests)
        await goto_app_page(page, "/")
        menu_button = page.locator('button[aria-controls="header-nav"]')
        header_nav = page.locator("#header-nav")
        if expects_mobile:
            assert await menu_button.is_visible(), f"navigation-breakpoints: {width}px should expose mobile navigation"
            assert await header_nav.is_hidden(), f"navigation-breakpoints: {width}px menu should start hidden"
            await assert_min_target_size(
                menu_button,
                f"navigation-breakpoints-{width}-trigger",
                min_width=44,
            )
            await menu_button.click()
            await assert_min_target_size(
                header_nav.locator("a, button"),
                f"navigation-breakpoints-{width}-controls",
            )
        else:
            assert await menu_button.is_hidden(), f"navigation-breakpoints: {width}px should hide mobile trigger"
            assert await header_nav.is_visible(), f"navigation-breakpoints: {width}px desktop nav should be visible"

        home_link = header_nav.locator('a[href="/"]').first
        active_state = await home_link.evaluate(
            """(node) => {
              const style = getComputedStyle(node);
              const marker = getComputedStyle(node, "::before");
              return {
                ariaCurrent: node.getAttribute("aria-current"),
                backgroundColor: style.backgroundColor,
                boxShadow: style.boxShadow,
                markerBackground: marker.backgroundColor,
                markerHeight: marker.height,
              };
            }"""
        )
        assert active_state["ariaCurrent"] == "page", (
            f"navigation-breakpoints: {width}px home link should expose aria-current: {active_state}"
        )
        assert active_state["backgroundColor"] not in ("rgba(0, 0, 0, 0)", "transparent"), (
            f"navigation-breakpoints: {width}px active link needs a non-color background: {active_state}"
        )
        # 底线标记：移动端是链路上的 ::before；桌面端是共用的滑动指示线（.nav-indicator）。
        has_shape_marker = (
            active_state["boxShadow"] != "none"
            or (
                active_state["markerBackground"] not in ("rgba(0, 0, 0, 0)", "transparent")
                and active_state["markerHeight"] not in ("auto", "0px")
            )
        )
        if not expects_mobile:
            indicator_state = await page.evaluate(
                """() => {
                  const mark = document.querySelector('#header-nav .nav-indicator');
                  const active = document.querySelector('#header-nav a[aria-current="page"]');
                  if (!mark || !active) return null;
                  const markBox = mark.getBoundingClientRect();
                  const activeBox = active.getBoundingClientRect();
                  return {
                    width: markBox.width,
                    opacity: parseFloat(getComputedStyle(mark).opacity),
                    aligned: Math.abs(markBox.left - activeBox.left) < 2
                      && Math.abs(markBox.width - activeBox.width) < 2,
                  };
                }"""
            )
            has_shape_marker = bool(
                indicator_state
                and indicator_state["width"] > 0
                and indicator_state["opacity"] > 0
                and indicator_state["aligned"]
            ), indicator_state
            assert has_shape_marker, (
                f"navigation-breakpoints: {width}px active link needs an aligned underline indicator: {indicator_state}"
            )
        else:
            assert has_shape_marker, (
                f"navigation-breakpoints: {width}px active link needs a non-color underline: {active_state}"
            )
        if width in (768, 1023, 1024):
            await page.screenshot(path=str(OUT_DIR / f"navigation-{width}.png"), full_page=True)
        snapshots.append({"width": width, "mobile": expects_mobile})
        metrics = await collect_page_metrics(page)
        await page.close()
    return {
        "name": "navigation-breakpoints",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
        "breakpoints": snapshots,
    }


async def audit_reduced_motion_route_scroll(browser):
    context = await browser.new_context(viewport={"width": 1440, "height": 900})
    await context.add_init_script(
        """(() => {
          const originalScrollTo = window.scrollTo.bind(window);
          window.__scrollCalls = [];
          window.scrollTo = (...args) => {
            window.__scrollCalls.push(args);
            return originalScrollTo(...args);
          };
        })();"""
    )
    page = await context.new_page()
    await page.emulate_media(reduced_motion="reduce")
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)
    await goto_app_page(page, "/")
    await page.locator('#header-nav a[href="/"]').first.click()
    await page.wait_for_function(
        "window.__scrollCalls.some((args) => args[0] && typeof args[0] === 'object' && 'behavior' in args[0])"
    )
    scroll_call = await page.evaluate(
        "window.__scrollCalls.map((args) => args[0]).filter((value) => value && typeof value === 'object' && 'behavior' in value).at(-1)"
    )
    assert scroll_call["behavior"] == "auto", (
        f"reduced-motion-scroll: current-route scroll should be immediate: {scroll_call}"
    )

    previous_scroll_call_count = await page.evaluate("window.__scrollCalls.length")
    await page.evaluate(
        "document.querySelector('#app').__vue_app__.config.globalProperties.$router.push('/#main-content')"
    )
    await page.wait_for_function(
        """(previousCount) => window.__scrollCalls
          .slice(previousCount)
          .some((args) => args[0] && typeof args[0] === 'object' && 'behavior' in args[0])""",
        arg=previous_scroll_call_count,
    )
    hash_scroll_call = await page.evaluate(
        """(previousCount) => window.__scrollCalls
          .slice(previousCount)
          .map((args) => args[0])
          .filter((value) => value && typeof value === 'object' && 'behavior' in value)
          .at(-1)""",
        previous_scroll_call_count,
    )
    assert hash_scroll_call["behavior"] == "auto", (
        f"reduced-motion-scroll: hash scroll should be immediate: {hash_scroll_call}"
    )
    metrics = await collect_page_metrics(page)
    await context.close()
    return {
        "name": "reduced-motion-scroll",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
        "scrollCall": scroll_call,
        "hashScrollCall": hash_scroll_call,
    }


def is_route_chunk(resource_url, chunk_name):
    basename = Path(urlparse(resource_url).path).name
    return re.fullmatch(
        rf"{re.escape(chunk_name)}-[A-Za-z0-9_-]+\.js",
        basename,
    ) is not None


async def audit_route_loading(browser, reduced_motion=False):
    context = await browser.new_context(
        viewport={"width": 1440, "height": 900},
        service_workers="block",
    )
    page = await context.new_page()
    if reduced_motion:
        await page.emulate_media(reduced_motion="reduce")
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    about_requested = asyncio.Event()
    release_about = asyncio.Event()

    async def delayed_about_handler(route):
        if is_route_chunk(route.request.url, "About"):
            about_requested.set()
            await release_about.wait()
        await route.continue_()

    await page.route("**/assets/js/*.js", delayed_about_handler)
    await goto_app_page(page, "/")
    await page.evaluate(
        "document.documentElement.style.scrollBehavior = 'auto'; window.scrollTo(0, 240)"
    )
    navbar = page.locator("nav").first
    await page.wait_for_function(
        "() => document.querySelector('nav')?.getBoundingClientRect().height === 54"
    )
    click_task = asyncio.create_task(page.locator('a[href="/About"]').first.click())
    await asyncio.wait_for(about_requested.wait(), timeout=2)

    progress = page.get_by_role("progressbar")
    try:
        await progress.wait_for(state="attached", timeout=1_000)
    except PlaywrightTimeoutError as exc:
        raise AssertionError("route-loading: progressbar was not attached") from exc
    assert await progress.get_attribute("aria-valuenow") is None, (
        "route-loading: indeterminate progress must not expose aria-valuenow"
    )
    await page.wait_for_timeout(150)
    assert await progress.is_visible(), "route-loading: progressbar was not visible after CSS delay"
    navbar_box = await navbar.bounding_box()
    progress_box = await progress.bounding_box()
    assert navbar_box and progress_box and abs(
        progress_box["y"] - (navbar_box["y"] + navbar_box["height"])
    ) <= 0.5, (
        f"route-loading: progressbar should touch compact navbar: "
        f"navbar={navbar_box}, progress={progress_box}"
    )

    if reduced_motion:
        progress_style = await progress.locator("span").evaluate(
            "(node) => ({ animationName: getComputedStyle(node).animationName, transform: getComputedStyle(node).transform })"
        )
        assert progress_style == {"animationName": "none", "transform": "none"}, (
            f"route-loading-reduced-motion: progress should remain static: {progress_style}"
        )
    else:
        await page.screenshot(path=str(OUT_DIR / "route-loading.png"), full_page=True)

    release_about.set()
    await click_task
    await wait_for_app_url(page, "/About")
    await progress.wait_for(state="detached", timeout=1_000)
    main = page.locator("#main-content")
    await page.wait_for_function(
        "() => document.activeElement === document.querySelector('#main-content')"
    )
    assert await main.evaluate("(node) => document.activeElement === node"), (
        "route-focus: main-content did not receive focus"
    )

    focused_link = page.locator('a[href="/About"]').first
    await focused_link.focus()
    await page.evaluate(
        "document.querySelector('#app').__vue_app__.config.globalProperties.$router.push('/About#main-content')"
    )
    await page.wait_for_timeout(50)
    assert await focused_link.evaluate("(node) => document.activeElement === node"), (
        "route-focus: hash navigation should preserve the current focused element"
    )

    metrics = await collect_page_metrics(page)
    await context.close()
    return {
        "name": "route-loading-reduced-motion" if reduced_motion else "route-loading",
        "path": "/About",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_concurrent_route_loading(browser):
    context = await browser.new_context(
        viewport={"width": 1440, "height": 900},
        service_workers="block",
    )
    page = await context.new_page()
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    requested = {"About": asyncio.Event(), "FriendlyLinks": asyncio.Event()}
    releases = {"About": asyncio.Event(), "FriendlyLinks": asyncio.Event()}

    async def delayed_route_handler(route):
        for chunk_name in requested:
            if is_route_chunk(route.request.url, chunk_name):
                requested[chunk_name].set()
                await releases[chunk_name].wait()
                break
        await route.continue_()

    await page.route("**/assets/js/*.js", delayed_route_handler)
    await goto_app_page(page, "/")
    await page.evaluate(
        """() => {
          const router = document.querySelector('#app').__vue_app__.config.globalProperties.$router;
          window.__routeNavigationState = {
            aboutDone: false,
            aboutFailureType: null,
            friendlyDone: false,
            friendlyFailureType: null,
          };
          router.push('/About').then((failure) => {
            window.__routeNavigationState.aboutDone = true;
            window.__routeNavigationState.aboutFailureType = failure?.type ?? null;
          });
        }"""
    )
    await asyncio.wait_for(requested["About"].wait(), timeout=2)
    await page.evaluate(
        """() => {
          const router = document.querySelector('#app').__vue_app__.config.globalProperties.$router;
          router.push('/FriendlyLinks').then((failure) => {
            window.__routeNavigationState.friendlyDone = true;
            window.__routeNavigationState.friendlyFailureType = failure?.type ?? null;
          });
        }"""
    )
    await asyncio.wait_for(requested["FriendlyLinks"].wait(), timeout=2)

    progress = page.get_by_role("progressbar")
    try:
        await progress.wait_for(state="attached", timeout=1_000)
    except PlaywrightTimeoutError as exc:
        raise AssertionError("route-concurrency: progressbar was not attached") from exc
    releases["About"].set()
    await page.wait_for_function("window.__routeNavigationState.aboutDone")
    about_failure_type = await page.evaluate("window.__routeNavigationState.aboutFailureType")
    assert about_failure_type is not None, (
        "route-concurrency: older About navigation was not cancelled"
    )
    assert await progress.count() == 1, (
        "route-concurrency: older navigation cleared current progress"
    )
    releases["FriendlyLinks"].set()
    await wait_for_app_url(page, "/FriendlyLinks")
    await page.wait_for_function("window.__routeNavigationState.friendlyDone")
    friendly_failure_type = await page.evaluate("window.__routeNavigationState.friendlyFailureType")
    assert friendly_failure_type is None, (
        f"route-concurrency: latest navigation failed: {friendly_failure_type}"
    )
    await progress.wait_for(state="detached", timeout=1_000)

    metrics = await collect_page_metrics(page)
    await context.close()
    return {
        "name": "route-concurrency",
        "path": "/FriendlyLinks",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_route_chunk_failure(browser):
    context = await browser.new_context(
        viewport={"width": 1440, "height": 900},
        service_workers="block",
    )
    page = await context.new_page()
    console_messages = []
    failed_requests = []
    expected_failure_urls = []
    attach_page_observers(page, console_messages, failed_requests)

    async def chunk_failure_handler(route):
        if is_route_chunk(route.request.url, "About"):
            expected_failure_urls.append(route.request.url)
            await route.abort("failed")
            return
        await route.continue_()

    await page.route("**/assets/js/*.js", chunk_failure_handler)
    await goto_app_page(page, "/")
    await page.locator('a[href="/About"]').first.click(no_wait_after=True)
    alert = page.get_by_role("alert")
    try:
        await alert.wait_for(timeout=1_000)
    except PlaywrightTimeoutError as exc:
        raise AssertionError("route-chunk-failure: localized recovery alert was not shown") from exc
    # modulepreload 与动态 import 可能分别请求同一块，完整请求次数仍由 Counter 校验。
    assert len(set(expected_failure_urls)) == 1, (
        f"route-chunk-failure: expected one unique intercepted About chunk: {expected_failure_urls}"
    )
    assert page.url == f"{BASE_URL}/", (
        f"route-chunk-failure: failed navigation should preserve the last successful URL: {page.url}"
    )
    assert await page.get_by_role("progressbar").count() == 0, (
        "route-chunk-failure: progressbar remained after failure"
    )
    retry_button = page.get_by_role("button", name="刷新重试")
    retry_box = await retry_button.bounding_box()
    assert retry_box and retry_box["height"] >= 44, (
        f"route-chunk-failure: retry target too small: {retry_box}"
    )
    await page.screenshot(path=str(OUT_DIR / "route-error.png"), full_page=True)
    metrics = await collect_page_metrics(page)

    await page.unroute("**/assets/js/*.js", chunk_failure_handler)
    async with page.expect_event("framenavigated") as navigation_info:
        await retry_button.click()
    assert (await navigation_info.value) == page.main_frame
    await page.wait_for_load_state("load")
    await page.locator(APP_READY_SELECTOR).wait_for(timeout=5_000)
    await page.wait_for_url(f"{BASE_URL}/About")
    assert await alert.count() == 0, "route-chunk-failure: recovery alert remained after reload"
    assert await page.get_by_role("progressbar").count() == 0, (
        "route-chunk-failure: progressbar remained after reload"
    )
    assert await page.locator("h1").inner_text() == "关于 RELAY-CN 团队", "route-chunk-failure: retry lost its target"
    recovered_url = page.url

    await context.close()
    return {
        "name": "route-chunk-failure",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "expectedFailedRequestUrls": expected_failure_urls,
        "metrics": metrics,
        "recoveredUrl": recovered_url,
    }


async def audit_provider_controls(browser):
    """合作伙伴轮播默认滚动；鼠标悬停暂时暂停，移开后继续；无显式暂停按钮。"""
    page = await browser.new_page(viewport={"width": 1440, "height": 1000})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)
    await goto_app_page(page, "/")

    assert await page.get_by_role("button", name="暂停滚动").count() == 0, (
        "provider-controls: pause button should not exist"
    )
    assert await page.get_by_role("button", name="继续滚动").count() == 0, (
        "provider-controls: resume button should not exist"
    )

    await assert_provider_ticker_moves(page, "provider-controls:idle")

    partner_heading = page.get_by_role("heading", name="合作伙伴 · 上游 · 设施供应商")
    assert await partner_heading.evaluate("(node) => node.tagName") == "H2"

    ticker = page.locator(".provider-ticker")
    await ticker.hover()
    await page.wait_for_timeout(50)
    paused_x = await get_provider_track_x(page)
    await page.wait_for_timeout(350)
    later_paused_x = await get_provider_track_x(page)
    assert abs(later_paused_x - paused_x) <= 0.5, "provider-controls: ticker kept moving while hovered"

    play_state = await page.locator(".provider-track").evaluate(
        "(node) => getComputedStyle(node).animationPlayState"
    )
    assert play_state == "paused", f"provider-controls: hover should pause animation: {play_state}"

    # 移开悬停后恢复滚动
    await partner_heading.hover()
    await page.wait_for_timeout(50)
    resumed_x = await get_provider_track_x(page)
    await page.wait_for_timeout(350)
    later_resumed_x = await get_provider_track_x(page)
    assert abs(later_resumed_x - resumed_x) > 1, "provider-controls: ticker did not resume after hover ends"

    # 轨道悬停会暂停动画，避免 logo 位移导致无法稳定悬停。
    await ticker.hover()
    first_logo = page.locator(".provider-logo img").first
    before_hover = await first_logo.evaluate(
        "(node) => ({ filter: getComputedStyle(node).filter, opacity: getComputedStyle(node).opacity })"
    )
    await first_logo.hover(timeout=5_000)
    after_hover = await first_logo.evaluate(
        "(node) => ({ filter: getComputedStyle(node).filter, opacity: getComputedStyle(node).opacity })"
    )
    assert after_hover == before_hover, "provider-controls: non-interactive logo changed on hover"

    metrics = await collect_page_metrics(page)
    await page.close()
    return {
        "name": "provider-controls",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_reduced_motion(browser):
    """减少动态下：装饰动效关闭，企业品牌打字机与合作伙伴轮播仍保留。"""
    page = await browser.new_page(viewport={"width": 390, "height": 900})
    await page.emulate_media(reduced_motion="reduce")
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30_000)
    await page.locator(".typing-text").wait_for(timeout=5_000)

    await page.wait_for_function(
        "(expected) => document.querySelector('.typing-text')?.textContent.trim() === expected",
        arg=HERO_LINE_ZH,
        timeout=8_000,
    )
    hero_line = (await page.locator(".typing-text").inner_text(timeout=1_000)).strip()

    initial_x = await get_provider_track_x(page)
    await page.wait_for_timeout(350)
    later_x = await get_provider_track_x(page)
    active_animations = await collect_active_motion_animations(page)
    brand_animation_names = {"caretBlink", "providerMarquee"}
    non_brand_animations = [
        item for item in active_animations if item.get("animationName") not in brand_animation_names
    ]
    accessible_logos = await page.locator(".provider-ticker").get_by_role("img").all()
    logo_names = [await logo.get_attribute("alt") for logo in accessible_logos]
    track_display = await page.locator(".provider-track").evaluate(
        "(node) => getComputedStyle(node).display"
    )
    assert await page.get_by_role("button", name="暂停滚动").count() == 0
    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "home-reduced-motion.png"), full_page=True)
    await page.close()

    assert hero_line == HERO_LINE_ZH, f"reduced-motion: hero typing did not complete: {hero_line}"
    assert abs(later_x - initial_x) > 1, "reduced-motion: enterprise partner marquee should keep moving"
    assert not non_brand_animations, f"reduced-motion: non-brand animations still running: {non_brand_animations}"
    assert len(logo_names) == 11 and len(set(logo_names)) == 11, f"reduced-motion: unique logos mismatch: {logo_names}"
    assert track_display == "flex", f"reduced-motion: provider track should stay marquee flex: {track_display}"
    return {
        "name": "home-reduced-motion",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_reduced_motion_runtime_change(browser):
    """运行时切换动态偏好时，企业品牌动效仍保持；无暂停按钮。"""
    page = await browser.new_page(viewport={"width": 390, "height": 900})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)
    await goto_app_page(page, "/")

    await assert_provider_ticker_moves(page, "reduced-motion-runtime:normal")

    await page.emulate_media(reduced_motion="reduce")
    await page.wait_for_timeout(120)
    assert await page.get_by_role("button", name="暂停滚动").count() == 0
    await assert_provider_ticker_moves(page, "reduced-motion-runtime:reduce")
    await page.wait_for_function(
        "(expected) => document.querySelector('.typing-text')?.textContent.trim() === expected",
        arg=HERO_LINE_ZH,
        timeout=8_000,
    )

    await page.emulate_media(reduced_motion="no-preference")
    await page.locator('button[aria-controls="header-nav"]').click()
    await page.locator('#header-nav a[href="/About"]').click()
    await wait_for_app_url(page, "/About")
    metrics = await collect_page_metrics(page)
    await page.close()
    return {
        "name": "reduced-motion-runtime",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_storage_blocked_locale(browser):
    context = await browser.new_context(viewport={"width": 1440, "height": 1000})
    await context.add_init_script(
        """Object.defineProperty(window, "localStorage", {
          configurable: true,
          get() {
            throw new DOMException("localStorage is blocked", "SecurityError");
          },
        });"""
    )
    page = await context.new_page()
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, "/")
    await page.locator('button[aria-label="语言"]').click()
    language_button = page.locator('button[aria-label="Language"]').first
    await language_button.wait_for(timeout=5_000)
    html_lang = await page.evaluate("document.documentElement.lang")
    meta_description = await get_meta_description(page)
    language_button_text = (await language_button.inner_text(timeout=1_000)).strip()
    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "storage-blocked-locale.png"), full_page=True)
    await context.close()

    assert html_lang == "en", f"storage-blocked: document language did not switch: {html_lang}"
    assert meta_description == PAGE_DESCRIPTIONS_EN["/"], f"storage-blocked: meta description mismatch: {meta_description}"
    assert language_button_text == "中文", f"storage-blocked: locale did not switch: {language_button_text}"
    return {
        "name": "storage-blocked-locale",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_english_accessibility_labels(browser):
    page = await browser.new_page(viewport={"width": 1440, "height": 1000})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, "/")
    await page.locator('button[aria-label="语言"]').click()
    await page.locator('button[aria-label="Language"]').wait_for(timeout=5_000)
    html_lang = await page.evaluate("document.documentElement.lang")
    assert html_lang == "en", f"english-a11y: document language did not switch: {html_lang}"
    await assert_meta_description(page, PAGE_DESCRIPTIONS_EN["/"], "english-a11y")
    await assert_home_heading_name(page, HOME_HEADING_EN, "english-a11y")
    await assert_map_semantics(page, HOME_NODE_LABELS_EN, "english-a11y")
    await assert_home_ctas(
        page,
        HOME_CTA_LABELS_EN,
        "row",
        "english-a11y",
        expected_hero_min_height=640,
    )
    await assert_home_metric_values(page, HOME_METRIC_VALUES_EN, "english-a11y")
    await assert_home_metric_notes(page, HOME_METRIC_NOTES_EN, "english-a11y")
    # 底栏语言切换是「镂空按钮 + 向上弹层」：触发器显示当前语言，弹层里当前项 aria-selected=true
    footer_lang_button = page.locator(".footer-lang-button")
    assert (await footer_lang_button.inner_text()).strip().startswith("EN"), (
        "footer-locale: trigger should show the active language: EN"
    )
    await footer_lang_button.click()
    footer_lang_options = page.locator(".footer-lang-option")
    assert await footer_lang_options.count() == 2, "footer-locale: expected two language options"
    selected_option = page.locator('.footer-lang-option[aria-selected="true"]')
    assert await selected_option.count() == 1, "footer-locale: exactly one option should be selected"
    assert (await selected_option.inner_text()).strip().startswith("English"), (
        "footer-locale: English option should be marked selected"
    )
    await page.keyboard.press("Escape")
    assert await page.locator(".footer-lang-menu").count() == 0, "footer-locale: Escape should close the menu"
    await page.get_by_role("group", name="RELAY-CN basic information", exact=True).wait_for(timeout=1_000)
    await page.get_by_role("region", name="Operational capability summary", exact=True).wait_for(timeout=1_000)
    await page.get_by_role("group", name="Partners", exact=True).wait_for(timeout=1_000)
    # 切换语言后也应保留默认轮播行为。
    await assert_provider_ticker_moves(page, "english-a11y")
    english_new_window_labels = await page.locator('a[target="_blank"]').evaluate_all(
        """(nodes) => nodes
          .map((node) => node.getAttribute("aria-label") || "")
          .filter(Boolean)"""
    )
    labels_with_cjk_separator = [
        label for label in english_new_window_labels
        if "，" in label
    ]
    assert not labels_with_cjk_separator, f"english-a11y: new-window labels should use English punctuation: {labels_with_cjk_separator}"
    await assert_footer_metadata(page, FOOTER_META_EN, "english-a11y")

    await page.locator('a[href="/About"]').first.click()
    await wait_for_app_url(page, "/About")
    await assert_page_title(page, PAGE_TITLE_ABOUT_EN, "english-a11y")
    await assert_meta_description(page, PAGE_DESCRIPTIONS_EN["/About"], "english-a11y")
    await assert_subpage_panel_label(page, SUBPAGE_PANEL_LABEL_ABOUT_EN, "english-a11y")
    await assert_about_metric_values(page, ABOUT_METRIC_VALUES_EN, "english-a11y")
    await page.locator('[aria-label="RELAY-CN data summary"]').wait_for(timeout=1_000)

    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "english-accessibility-labels.png"), full_page=True)
    await page.close()
    return {
        "name": "english-accessibility-labels",
        "path": "/",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


async def audit_not_found_route(browser):
    page = await browser.new_page(viewport={"width": 390, "height": 720})
    console_messages = []
    failed_requests = []
    attach_page_observers(page, console_messages, failed_requests)

    await goto_app_page(page, "/missing-route")
    await assert_page_title(page, PAGE_TITLES_ZH["/missing-route"], "not-found")
    await assert_meta_description(page, PAGE_DESCRIPTIONS_ZH["/missing-route"], "not-found")
    await page.locator(".not-found").wait_for(timeout=5_000)
    not_found_text = (await page.locator(".not-found").inner_text(timeout=1_000)).strip()
    heading_text = (await page.get_by_role("heading", name="404").inner_text(timeout=1_000)).strip()
    home_link_count = await page.get_by_role("link", name="返回首页").count()
    navbar_count = await page.locator("nav").count()
    navbar_visible = await page.locator("nav").is_visible()
    not_found_box = await page.locator(".not-found").bounding_box()
    viewport_height = await page.evaluate("window.innerHeight")
    metrics = await collect_page_metrics(page)
    await page.screenshot(path=str(OUT_DIR / "not-found-mobile.png"), full_page=True)
    await page.close()

    assert "没有找到这个页面" in not_found_text, f"not-found: localized text was not rendered: {not_found_text}"
    assert heading_text == "404", f"not-found: heading was not accessible: {heading_text}"
    assert home_link_count == 1, "not-found: home link was not accessible"
    assert navbar_count == 0, f"not-found: navbar should not be mounted: {navbar_count}"
    assert not navbar_visible, "not-found: navbar should be hidden"
    assert not_found_box and abs(not_found_box["y"]) <= 0.01, (
        f"not-found: no-nav page should start at viewport top: {not_found_box}"
    )
    assert not_found_box and not_found_box["height"] >= viewport_height - 1, (
        f"not-found: no-nav page should fill dynamic viewport: {not_found_box}"
    )
    return {
        "name": "not-found-mobile",
        "path": "/missing-route",
        "console": console_messages,
        "failedRequests": failed_requests,
        "metrics": metrics,
    }


def assert_page_result(result):
    name = result["name"]
    expected_failure_counts = Counter(result.get("expectedFailedRequestUrls", []))
    observed_failure_counts = Counter(request["url"] for request in result["failedRequests"])
    expected_failure_urls = set(expected_failure_counts)
    unexpected_failed_requests = [
        request for request in result["failedRequests"]
        if request["url"] not in expected_failure_urls
    ]
    # WebGL 上下文丢失是浏览器/驱动层面的告警：页面已自动降级为静态地图，不算缺陷。
    benign_console_patterns = ("CONTEXT_LOST_WEBGL", "LoseContext: context lost")
    unexpected_console = [
        message for message in result["console"]
        if (
            message["type"] == "pageerror"
            or message.get("location", {}).get("url") not in expected_failure_urls
        )
        and not any(pattern in message["text"] for pattern in benign_console_patterns)
    ]

    assert not unexpected_failed_requests, f"{name}: failed requests: {unexpected_failed_requests}"
    assert observed_failure_counts == expected_failure_counts, (
        f"{name}: request failure counts mismatch: expected={expected_failure_counts}, observed={observed_failure_counts}"
    )
    assert not unexpected_console, f"{name}: console messages: {unexpected_console}"

    snapshots = result.get("metricSnapshots", {"default": result["metrics"]})

    for snapshot_name, metrics in snapshots.items():
        assert_metric_snapshot(name, snapshot_name, metrics)


async def assert_min_target_size(locator, name, min_width=None, min_height=44):
    boxes = await locator.evaluate_all(
        """(nodes) => nodes.map((node) => {
          const box = node.getBoundingClientRect();
          const style = getComputedStyle(node);
          return {
            text: node.textContent.trim(),
            width: box.width,
            height: box.height,
            visible: box.width > 0 && box.height > 0 && style.display !== "none" && style.visibility !== "hidden",
          };
        }).filter((item) => item.visible)"""
    )
    assert boxes, f"{name}: no visible targets were found"
    invalid = [
        box for box in boxes
        if box["height"] + TOUCH_TARGET_EPSILON_PX < min_height
        or (min_width is not None and box["width"] + TOUCH_TARGET_EPSILON_PX < min_width)
    ]
    assert not invalid, f"{name}: targets below minimum size: {invalid}"


def assert_metric_snapshot(name, snapshot_name, metrics):
    resources = metrics["resources"]
    external_resources = [
        r for r in resources
        if is_external_resource(r["name"])
    ]
    font_resources = [r for r in resources if ".woff" in r["name"] or ".ttf" in r["name"]]
    external_icon_css = [
        r for r in resources
        if "MaterialDesign-Webfont" in r["name"] or "lib.baomitu.com" in r["name"]
    ]
    visible_icons = [
        icon for icon in metrics["iconBoxes"]
        if icon["width"] > 0 and icon["height"] > 0 and icon["pathCount"] > 0
    ]
    unsafe_blank_links = [
        link for link in metrics.get("blankLinks", [])
        if "noopener" not in link["relTokens"] or "noreferrer" not in link["relTokens"]
    ]
    unnamed_new_window_links = [
        link for link in metrics.get("blankLinks", [])
        if not any(token in link["ariaLabel"] for token in NEW_WINDOW_LABEL_TOKENS)
    ]
    unstable_provider_logos = [
        logo for logo in metrics.get("providerLogoImages", [])
        if logo["widthAttr"] != "232" or logo["heightAttr"] != "82"
    ]
    undersized_footer_locale_buttons = [
        button for button in metrics.get("footerLocaleButtons", [])
        if button["width"] < 44 or button["height"] < 44
    ]
    exposed_duplicated_provider_logos = [
        logo for logo in metrics.get("providerLogoImages", [])
        if logo["alt"] == "" and logo["wrapperAriaHidden"] != "true"
    ]
    low_contrast_accent_text = [
        sample for sample in metrics.get("accentTextContrast", [])
        if sample["ratio"] is None or sample["ratio"] < MIN_TEXT_CONTRAST_RATIO
    ]
    skip_links = metrics.get("skipLinks", [])
    main_targets = metrics.get("mainTargets", [])

    prefix = f"{name}/{snapshot_name}"
    assert metrics["mainCount"] == 1, f"{prefix}: expected one main landmark, got {metrics['mainCount']}"
    assert metrics["visibleMainCount"] == 1, f"{prefix}: expected one visible main landmark, got {metrics['visibleMainCount']}"
    assert len(skip_links) == 1, f"{prefix}: expected one skip link, got {skip_links}"
    assert skip_links[0]["href"] == "#main-content", f"{prefix}: skip link target mismatch: {skip_links}"
    assert len(main_targets) == 1, f"{prefix}: expected one main-content target, got {main_targets}"
    assert main_targets[0]["tabIndex"] == "-1", f"{prefix}: main-content target should be focusable: {main_targets}"
    assert not external_resources, f"{prefix}: unexpected external resources: {external_resources}"
    assert not metrics["horizontalOverflow"], f"{prefix}: horizontal overflow"
    assert metrics["mdiCount"] == 0, f"{prefix}: stale mdi nodes found"
    assert not font_resources, f"{prefix}: unexpected font resources: {font_resources}"
    assert not external_icon_css, f"{prefix}: external icon CSS loaded: {external_icon_css}"
    assert len(visible_icons) == len(metrics["iconBoxes"]), f"{prefix}: invisible local SVG icon"
    assert not unsafe_blank_links, f"{prefix}: unsafe target blank links: {unsafe_blank_links}"
    assert not unnamed_new_window_links, f"{prefix}: target blank links should announce new window: {unnamed_new_window_links}"
    assert not unstable_provider_logos, f"{prefix}: provider logo intrinsic size missing: {unstable_provider_logos}"
    assert not undersized_footer_locale_buttons, f"{prefix}: footer locale buttons are too small: {undersized_footer_locale_buttons}"
    assert not exposed_duplicated_provider_logos, f"{prefix}: duplicated provider logos should be hidden: {exposed_duplicated_provider_logos}"
    assert not low_contrast_accent_text, f"{prefix}: accent text contrast too low: {low_contrast_accent_text}"


async def collect_page_metrics(page):
    return await page.evaluate(
        """() => {
          const parseHexColor = (value) => {
            const hex = value.trim().replace("#", "");
            if (!/^[0-9a-fA-F]{6}$/.test(hex)) {
              return null;
            }
            return {
              r: Number.parseInt(hex.slice(0, 2), 16),
              g: Number.parseInt(hex.slice(2, 4), 16),
              b: Number.parseInt(hex.slice(4, 6), 16),
            };
          };
          const relativeChannel = (channel) => {
            const value = channel / 255;
            return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
          };
          const relativeLuminance = (color) => (
            0.2126 * relativeChannel(color.r)
            + 0.7152 * relativeChannel(color.g)
            + 0.0722 * relativeChannel(color.b)
          );
          const contrastRatio = (foreground, background) => {
            const foregroundColor = parseHexColor(foreground);
            const backgroundColor = parseHexColor(background);
            if (!foregroundColor || !backgroundColor) {
              return null;
            }
            const lighter = Math.max(relativeLuminance(foregroundColor), relativeLuminance(backgroundColor));
            const darker = Math.min(relativeLuminance(foregroundColor), relativeLuminance(backgroundColor));
            return Number(((lighter + 0.05) / (darker + 0.05)).toFixed(2));
          };
          const rootStyle = getComputedStyle(document.documentElement);
          const portalBlue = rootStyle.getPropertyValue("--portal-blue").trim();
          const portalPaper = rootStyle.getPropertyValue("--portal-paper").trim();
          const portalSurface = rootStyle.getPropertyValue("--portal-surface").trim();
          const resources = performance.getEntriesByType("resource").map((entry) => ({
            name: entry.name,
            initiatorType: entry.initiatorType,
            transferSize: entry.transferSize,
          }));
          const icons = [...document.querySelectorAll(".icon-symbol")].map((node) => ({
            width: Math.round(node.getBoundingClientRect().width),
            height: Math.round(node.getBoundingClientRect().height),
            pathCount: node.querySelectorAll("path").length,
          }));
          const blankLinks = [...document.querySelectorAll('a[target="_blank"]')].map((node) => ({
            href: node.href,
            text: node.textContent.trim(),
            ariaLabel: node.getAttribute("aria-label") || "",
            relTokens: node.relList ? [...node.relList] : node.rel.split(/\\s+/).filter(Boolean),
          }));
          const skipLinks = [...document.querySelectorAll("a.skip-link")].map((node) => ({
            href: node.getAttribute("href") || "",
            text: node.textContent.trim(),
          }));
          const providerLogoImages = [...document.querySelectorAll(".provider-logo")].map((node) => ({
            alt: node.querySelector("img")?.getAttribute("alt") || "",
            wrapperAriaHidden: node.getAttribute("aria-hidden") || "",
            widthAttr: node.querySelector("img")?.getAttribute("width") || "",
            heightAttr: node.querySelector("img")?.getAttribute("height") || "",
          }));
          const footerLocaleButtons = [...document.querySelectorAll("footer button")].map((node) => {
            const box = node.getBoundingClientRect();
            return {
              text: node.textContent.trim(),
              width: Math.round(box.width),
              height: Math.round(box.height),
            };
          });
          const mainNodes = [...document.querySelectorAll("main")];
          const mainTargets = [...document.querySelectorAll("main#main-content")].map((node) => ({
            tabIndex: node.getAttribute("tabindex") || "",
          }));
          const accentTextContrast = [
            { name: "portal-blue-on-paper", foreground: portalBlue, background: portalPaper },
            { name: "portal-blue-on-surface", foreground: portalBlue, background: portalSurface },
            { name: "portal-blue-on-white", foreground: portalBlue, background: "#ffffff" },
          ].map((sample) => ({
            ...sample,
            ratio: contrastRatio(sample.foreground, sample.background),
          }));
          const visibleMainCount = mainNodes.filter((node) => {
            const box = node.getBoundingClientRect();
            const style = getComputedStyle(node);
            return box.width > 0 && box.height > 0 && style.display !== "none" && style.visibility !== "hidden";
          }).length;
          return {
            resources,
            horizontalOverflow: document.body.scrollWidth > window.innerWidth,
            mdiCount: document.querySelectorAll(".mdi").length,
            iconBoxes: icons,
            blankLinks,
            skipLinks,
            providerLogoImages,
            footerLocaleButtons,
            accentTextContrast,
            mainTargets,
            mainCount: mainNodes.length,
            visibleMainCount,
          };
        }"""
    )


async def assert_home_heading_name(page, expected_name, name):
    heading_count = await page.get_by_role("heading", name=expected_name).count()
    assert heading_count == 1, f"{name}: home heading accessible name mismatch"


async def assert_page_title(page, expected_title, name):
    actual_title = await page.title()
    assert actual_title == expected_title, f"{name}: page title mismatch: {actual_title}"


async def get_meta_description(page):
    description = page.locator('meta[name="description"]')
    if await description.count() == 0:
        return ""
    return await description.first.get_attribute("content") or ""


async def assert_meta_description(page, expected_description, name):
    actual_description = await get_meta_description(page)
    assert actual_description == expected_description, f"{name}: meta description mismatch: {actual_description}"


async def assert_map_semantics(page, expected_cities, name):
    topology_map = page.locator(".topology-map")
    assert await topology_map.get_attribute("aria-hidden") == "true", (
        f"{name}: topology map should be hidden from assistive technology"
    )
    accessible_city_text = await page.locator(".node-list li").all_inner_texts()
    assert [value.strip() for value in accessible_city_text] == expected_cities, (
        f"{name}: accessible city list mismatch"
    )
    # 有 WebGL 时只渲染 canvas，图形兜底图片按需挂载；出现时必须是无 alt 的装饰图。
    map_images = topology_map.locator("img")
    for index in range(await map_images.count()):
        image_alt = await map_images.nth(index).get_attribute("alt")
        assert (image_alt or "") == "", (
            f"{name}: decorative map image should have empty alt: {image_alt!r}"
        )


async def assert_subpage_panel_label(page, expected_text, name):
    actual_text = (await page.locator(".subpage-panel > span").inner_text(timeout=1_000)).strip()
    assert actual_text == expected_text, f"{name}: subpage panel label mismatch: {actual_text}"
    # 视觉标题可能经 text-transform 转大写，无障碍名称保留原始大小写。
    assert await page.get_by_role("group", name=re.compile(f"^{re.escape(expected_text)}$", re.IGNORECASE)).count() == 1, (
        f"{name}: panel summary must have an accessible group name"
    )


async def assert_home_ctas(
    page,
    expected_labels,
    expected_layout,
    name,
    expected_hero_min_height=None,
):
    hero = page.locator(".portal-hero")
    console_cta = hero.locator(f'a.hero-action--primary[href="{CONSOLE_URL}"]')
    docs_cta = hero.locator(f'a.hero-action--secondary[href="{DOCS_URL}"]')

    assert await console_cta.count() == 1, f"{name}: expected one console CTA"
    assert await docs_cta.count() == 1, f"{name}: expected one docs CTA"
    assert await hero.locator(".hero-action").count() == 2, f"{name}: expected exactly two hero CTAs"
    assert await hero.locator(".hero-copy > .hero-lead + .hero-actions").count() == 1, (
        f"{name}: hero actions should immediately follow the lead"
    )
    assert await hero.locator(".hero-copy > .hero-actions + .hero-foundation").count() == 1, (
        f"{name}: hero foundation should immediately follow the actions"
    )

    geometry = await hero.locator(".hero-actions").evaluate(
        """(actions) => {
          const readBox = (node) => {
            const box = node.getBoundingClientRect();
            return {
              x: box.x,
              y: box.y,
              width: box.width,
              height: box.height,
            };
          };
          return {
            actions: readBox(actions),
            console: readBox(actions.querySelector('.hero-action--primary')),
            docs: readBox(actions.querySelector('.hero-action--secondary')),
          };
        }"""
    )
    cta_boxes = {
        "console": geometry["console"],
        "docs": geometry["docs"],
    }
    for key, locator in (("console", console_cta), ("docs", docs_cta)):
        visible_text = (await locator.inner_text(timeout=1_000)).strip()
        aria_label = await locator.get_attribute("aria-label") or ""
        rel_tokens = (await locator.get_attribute("rel") or "").split()
        box = cta_boxes[key]

        assert visible_text == expected_labels[key], f"{name}: {key} CTA text mismatch: {visible_text}"
        assert aria_label == expected_labels[f"{key}_accessible"], (
            f"{name}: {key} CTA accessible label mismatch: {aria_label}"
        )
        assert await locator.get_attribute("target") == "_blank", f"{name}: {key} CTA target mismatch"
        assert {"noopener", "noreferrer"}.issubset(rel_tokens), f"{name}: {key} CTA rel mismatch"
        assert box and box["height"] + TOUCH_TARGET_EPSILON_PX >= 44, (
            f"{name}: {key} CTA is below 44px: {box}"
        )
        assert box["width"] + TOUCH_TARGET_EPSILON_PX >= 44, (
            f"{name}: {key} CTA touch width is below 44px: {box}"
        )

    await console_cta.hover()
    await page.wait_for_timeout(250)
    hover_contrast = await console_cta.evaluate(
        """(node) => {
          const parseColor = (value) => {
            const match = value.match(/rgba?\\(([^)]+)\\)/);
            if (!match) return null;
            const channels = match[1].split(',').map((channel) => Number.parseFloat(channel.trim()));
            return channels.length >= 3 ? channels.slice(0, 3) : null;
          };
          const channel = (value) => {
            const normalized = value / 255;
            return normalized <= 0.03928
              ? normalized / 12.92
              : ((normalized + 0.055) / 1.055) ** 2.4;
          };
          const luminance = (color) => (
            0.2126 * channel(color[0])
            + 0.7152 * channel(color[1])
            + 0.0722 * channel(color[2])
          );
          const style = getComputedStyle(node);
          const foreground = parseColor(style.color);
          const background = parseColor(style.backgroundColor);
          if (!foreground || !background) return null;
          const lighter = Math.max(luminance(foreground), luminance(background));
          const darker = Math.min(luminance(foreground), luminance(background));
          return (lighter + 0.05) / (darker + 0.05);
        }"""
    )
    assert hover_contrast is not None and hover_contrast >= MIN_TEXT_CONTRAST_RATIO, (
        f"{name}: primary CTA hover contrast too low: {hover_contrast}"
    )
    console_box = cta_boxes["console"]
    docs_box = cta_boxes["docs"]
    if expected_layout == "stacked":
        actions_box = geometry["actions"]
        assert actions_box, f"{name}: hero actions container has no layout box"
        assert round(console_box["width"]) == round(docs_box["width"]), (
            f"{name}: stacked CTA widths differ: {cta_boxes}"
        )
        assert abs(console_box["y"] - docs_box["y"]) > 1, (
            f"{name}: stacked CTAs remained on one row: {cta_boxes}"
        )
        for key, box in cta_boxes.items():
            assert abs(box["width"] - actions_box["width"]) <= 1, (
                f"{name}: {key} CTA does not fill the stacked actions width: "
                f"CTA={box}, actions={actions_box}"
            )
    else:
        assert expected_layout == "row", f"{name}: unsupported CTA layout expectation: {expected_layout}"
        assert abs(console_box["y"] - docs_box["y"]) <= 1, (
            f"{name}: row CTAs do not share a row: {cta_boxes}"
        )
        assert console_box["x"] + console_box["width"] <= docs_box["x"], (
            f"{name}: row CTAs overlap or have reversed order: {cta_boxes}"
        )

    if expected_hero_min_height is not None:
        actual_min_height = await hero.evaluate("(node) => getComputedStyle(node).minHeight")
        assert actual_min_height == f"{expected_hero_min_height}px", (
            f"{name}: hero min-height mismatch: {actual_min_height}"
        )


async def assert_home_metric_values(page, expected_values, name):
    actual_values = await page.locator(".metric-value").evaluate_all(
        """(nodes) => nodes.map((node) => node.getAttribute("aria-label"))"""
    )
    assert actual_values == expected_values, f"{name}: home metric values mismatch: {actual_values}"
    for value in expected_values:
        assert await page.get_by_role("group", name=value, exact=True).count() == 1, (
            f"{name}: metric must expose its full value as an accessible name: {value}"
        )


async def assert_home_metric_notes(page, expected_notes, name):
    notes = page.locator(".metric-item .metric-note")
    note_count = await notes.count()
    assert note_count == len(expected_notes), f"{name}: expected {len(expected_notes)} metric notes, got {note_count}"

    actual_notes = [value.strip() for value in await notes.all_inner_texts()]
    assert actual_notes == expected_notes, f"{name}: metric notes mismatch: {actual_notes}"
    assert await page.locator(".metric-item .metric-value + .metric-note").count() == len(expected_notes), (
        f"{name}: each metric note should immediately follow its value"
    )
    for index, note in enumerate(await notes.all()):
        assert await note.is_visible(), f"{name}: metric note {index + 1} is not visible"


async def assert_about_metric_values(page, expected_values, name):
    actual_values = await page.locator(".subpage-metric-grid > div > span").evaluate_all(
        """(nodes) => nodes.map((node) => node.textContent.trim())"""
    )
    assert actual_values == expected_values, f"{name}: about metric values mismatch: {actual_values}"


async def assert_coverage_cities(page, expected_values, name):
    """多节点覆盖：球面只用标记点表示节点，地名统一由无障碍列表承担。"""
    list_values = await page.locator(".node-list li").evaluate_all(
        """(nodes) => nodes.map((node) => node.textContent.trim())"""
    )
    assert list_values == expected_values, f"{name}: coverage city list mismatch: {list_values}"

    globe_canvas_count = await page.locator(".topology-map canvas").count()
    assert globe_canvas_count == 1, f"{name}: expected exactly one globe canvas: {globe_canvas_count}"

    decorative_labels = await page.locator(".topology-map .map-node-label").count()
    assert decorative_labels == 0, f"{name}: city names should not be drawn over the globe"


async def assert_mobile_resource_link_layout(page, name):
    invalid_links = await page.locator(".resource-link").evaluate_all(
        """(links) => links.map((link) => {
          const leadingIcon = link.querySelector(":scope > .resource-icon");
          const text = link.querySelector(":scope > span");
          const openIcon = link.querySelector(":scope > .resource-open-icon");
          const leadingBox = leadingIcon?.getBoundingClientRect();
          const textBox = text?.getBoundingClientRect();
          const openBox = openIcon?.getBoundingClientRect();
          const valid = leadingBox && textBox && openBox
            && leadingBox.left < textBox.left
            && textBox.right < openBox.left
            && openBox.top <= textBox.bottom;

          return valid ? null : {
            text: text?.textContent.trim() || "",
            leadingIconLeft: leadingBox ? Math.round(leadingBox.left) : null,
            textLeft: textBox ? Math.round(textBox.left) : null,
            textRight: textBox ? Math.round(textBox.right) : null,
            openIconLeft: openBox ? Math.round(openBox.left) : null,
            openIconTop: openBox ? Math.round(openBox.top) : null,
            textBottom: textBox ? Math.round(textBox.bottom) : null,
          };
        }).filter(Boolean)"""
    )
    assert not invalid_links, f"{name}: mobile resource link icons should stay aligned: {invalid_links}"


async def assert_footer_metadata(page, expected_meta, name):
    footer = page.locator("footer")
    footer_text = await footer.inner_text(timeout=1_000)
    for key, expected_text in expected_meta.items():
        assert expected_text in footer_text, f"{name}: footer {key} mismatch: {footer_text}"

    assert "SYSTEM ONLINE" not in footer_text, f"{name}: footer exposes an unsupported health claim"

    # 语言切换改成「镂空按钮 + 向上弹层」后，触发器与选项都必须是 44px 触控尺寸
    lang_button = footer.locator(".footer-lang-button")
    assert await lang_button.count() == 1, f"{name}: expected one footer language trigger"
    assert await lang_button.get_attribute("aria-haspopup") == "listbox", (
        f"{name}: footer language trigger should advertise a listbox"
    )
    await assert_min_target_size(lang_button, f"{name}: footer-language-trigger")


async def get_provider_track_x(page):
    return await page.locator(".provider-track").evaluate(
        """(node) => {
          const transform = getComputedStyle(node).transform;
          return transform === "none" ? 0 : new DOMMatrixReadOnly(transform).m41;
        }"""
    )


async def assert_provider_ticker_moves(page, name):
    initial_x = await get_provider_track_x(page)
    await page.wait_for_timeout(350)
    later_x = await get_provider_track_x(page)
    assert abs(later_x - initial_x) > 1, f"{name}: provider ticker did not move: {initial_x} -> {later_x}"


async def collect_active_motion_animations(page):
    return await page.evaluate(
        """() => document.getAnimations({ subtree: true })
          .filter((animation) => {
            const timing = animation.effect?.getComputedTiming?.();
            const target = animation.effect?.target;
            if (!timing || !(target instanceof Element)) {
              return false;
            }

            const box = target.getBoundingClientRect();
            const style = getComputedStyle(target);
            const visible = box.width > 0 && box.height > 0 && style.display !== "none" && style.visibility !== "hidden";
            const longRunning = timing.iterations === Infinity || timing.duration > 100;
            return visible && longRunning && animation.playState === "running";
          })
          .map((animation) => {
            const target = animation.effect.target;
            const timing = animation.effect.getComputedTiming();
            return {
              animationName: animation.animationName || "",
              className: typeof target.className === "string" ? target.className : "",
              duration: timing.duration,
              iterations: timing.iterations === Infinity ? "Infinity" : timing.iterations,
            };
          })"""
    )


def is_external_resource(resource_url):
    parsed = urlparse(resource_url)
    if parsed.scheme not in ("http", "https"):
        return False
    return parsed.netloc != f"{HOST}:{PORT}"


async def run_browser_smoke():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            cases = [
                ("/", "home-desktop", {"width": 1440, "height": 1100}),
                ("/", "home-mobile", {"width": 390, "height": 900}),
                ("/", "home-cta-639", {"width": 639, "height": 900}),
                ("/", "home-cta-640", {"width": 640, "height": 900}),
                ("/About", "about-desktop", {"width": 1440, "height": 1000}),
                ("/About", "about-mobile", {"width": 390, "height": 900}),
                ("/FriendlyLinks", "links-desktop", {"width": 1440, "height": 1000}),
                ("/FriendlyLinks", "links-mobile", {"width": 390, "height": 900}),
                ("/Tos", "tos-mobile", {"width": 390, "height": 900}),
            ]
            results = []
            for path, name, viewport in cases:
                result = await audit_page(browser, path, name, viewport)
                assert_page_result(result)
                results.append(result)
            result = await audit_navigation_breakpoints(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_mobile_navigation(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_navigation_dismissal(browser)
            assert_page_result(result)
            results.append(result)
            for action in ("language", "current-page", "current-submenu"):
                result = await audit_navigation_in_place(browser, action)
                assert_page_result(result)
                results.append(result)
            result = await audit_reduced_motion_route_scroll(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_desktop_dropdown_current(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_route_loading(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_route_loading(browser, reduced_motion=True)
            assert_page_result(result)
            results.append(result)
            result = await audit_concurrent_route_loading(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_route_chunk_failure(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_provider_controls(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_reduced_motion(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_reduced_motion_runtime_change(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_storage_blocked_locale(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_english_accessibility_labels(browser)
            assert_page_result(result)
            results.append(result)
            result = await audit_not_found_route(browser)
            assert_page_result(result)
            results.append(result)
        finally:
            await browser.close()
    return results


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    server = start_preview_server()
    try:
        wait_for_preview()
        results = asyncio.run(run_browser_smoke())
        (OUT_DIR / "summary.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Playwright smoke passed: {len(results)} pages")
    finally:
        stop_preview(server)


if __name__ == "__main__":
    main()
