/**
 * History API Client Router for TuneRight SPA.
 * - Matches all clean Vietnamese routes aligned 100% with vercel.json rewrites.
 * - Safely handles malformed percent-encoded URLs without throwing URIError (EV-14).
 * - Exposes a monotonic route generation counter to cancel stale async renders (IF-12).
 */

const routes = [];
let notFoundHandler = null;
let afterNavigateHook = null;
let routeGeneration = 0;

function compilePattern(pattern) {
  const paramNames = [];
  const escaped = pattern
    .replace(/\/+$/, "")
    .replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
    .replace(/:([a-zA-Z0-9_]+)/g, (_, name) => {
      paramNames.push(name);
      return "([^/]+)";
    });
  const normalized = escaped || "";
  return {
    regex: new RegExp(`^${normalized}/?$`),
    paramNames,
  };
}

export function getRouteGeneration() {
  return routeGeneration;
}

export function isRouteActive(gen) {
  return gen === routeGeneration;
}

export function registerRoute(pattern, handler) {
  routes.push({
    pattern,
    ...compilePattern(pattern),
    handler,
  });
}

export function setNotFound(handler) {
  notFoundHandler = handler;
}

export function setAfterNavigate(fn) {
  afterNavigateHook = fn;
}

export function currentPath() {
  const p = window.location.pathname.replace(/\/+$/, "");
  return p || "/";
}

export function currentQuery() {
  return new URLSearchParams(window.location.search);
}

export function navigate(to, { replace = false } = {}) {
  const target = to || "/";
  if (replace) {
    window.history.replaceState({}, "", target);
  } else {
    window.history.pushState({}, "", target);
  }
  return resolveCurrentRoute();
}

export async function resolveCurrentRoute() {
  routeGeneration += 1;
  const gen = routeGeneration;
  const path = currentPath();
  const query = currentQuery();

  for (const route of routes) {
    const match = route.regex.exec(path);
    if (match) {
      const params = {};
      let malformedEncoding = false;
      for (let idx = 0; idx < route.paramNames.length; idx += 1) {
        const name = route.paramNames[idx];
        const rawSegment = match[idx + 1] || "";
        try {
          params[name] = decodeURIComponent(rawSegment);
        } catch {
          malformedEncoding = true;
          break;
        }
      }

      if (malformedEncoding) {
        if (notFoundHandler && isRouteActive(gen)) {
          await notFoundHandler({ path, params: {}, query, generation: gen });
        }
        if (afterNavigateHook && isRouteActive(gen)) afterNavigateHook(path);
        return;
      }

      await route.handler({ path, params, query, generation: gen });
      if (afterNavigateHook && isRouteActive(gen)) afterNavigateHook(path);
      return;
    }
  }

  if (notFoundHandler && isRouteActive(gen)) {
    await notFoundHandler({ path, params: {}, query, generation: gen });
  }
  if (afterNavigateHook && isRouteActive(gen)) afterNavigateHook(path);
}

export function initRouterListeners() {
  window.addEventListener("popstate", () => {
    resolveCurrentRoute();
  });

  // Intercept internal SPA anchor clicks safely (never hijacking external links or downloads)
  document.addEventListener("click", (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    const anchor = event.target instanceof Element ? event.target.closest("a[href]") : null;
    if (!anchor) return;
    if (anchor.hasAttribute("download") || anchor.getAttribute("target") === "_blank") return;
    const href = anchor.getAttribute("href") || "";
    if (!href.startsWith("/") || href.startsWith("//") || href.startsWith("/api/")) return;
    event.preventDefault();
    navigate(href);
    window.scrollTo({ top: 0, behavior: "instant" });
  });
}
