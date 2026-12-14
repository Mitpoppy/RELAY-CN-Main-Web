/**
 * 创建可持续监听的媒体查询。浏览器缺少查询或成对的监听接口时返回 null，
 * 调用方可据此选择静态展示或改用窗口尺寸。
 *
 * @param {string} query CSS 媒体查询表达式。
 * @returns {{readonly matches: boolean, listen: (callback: () => void) => () => void} | null}
 *   matches 始终读取最新结果，listen 返回本次订阅的解除函数。
 */
export function createMediaQuery(query) {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return null;
  }
  const media = window.matchMedia(query);
  const modern = typeof media?.addEventListener === 'function' && typeof media.removeEventListener === 'function';
  if (!modern && !(typeof media?.addListener === 'function' && typeof media.removeListener === 'function')) {
    return null;
  }
  return {
    get matches() { return media.matches; },
    listen(callback) {
      if (modern) {
        media.addEventListener('change', callback);
        return () => media.removeEventListener('change', callback);
      }
      // 旧版 WebView 的 MediaQueryList 只接收回调，不接受事件名。
      media.addListener(callback);
      return () => media.removeListener(callback);
    },
  };
}
