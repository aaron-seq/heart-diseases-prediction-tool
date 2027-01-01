import { test, expect, type Page } from '@playwright/test'

const health = {
  status: 'healthy',
  timestamp: '2026-11-03T00:00:00Z',
  version: 'test-fixture',
  model_status: {
    is_model_healthy: true, model_version: 'synthetic', last_training_date: 'unknown',
    model_accuracy: 0, total_predictions_made: 0, average_response_time_ms: 0,
  },
}

const degradedHealth = {
  status: 'degraded',
  timestamp: '2026-11-03T00:00:00Z',
  version: 'test-fixture',
  model_status: {
    is_model_healthy: false, model_version: 'unknown', last_training_date: 'unknown',
    model_accuracy: 0, total_predictions_made: 0, average_response_time_ms: 0,
  },
}

function getApiURL(projectName: string, baseURL: string | undefined): string {
  return projectName === 'configured-api'
    ? 'http://127.0.0.1:4180/api/v1/health'
    : `${baseURL}/api/v1/health`
}

async function routeOnlyAppAndHealth(
  page: Page,
  baseURL: string | undefined,
  apiURL: string,
  handler: Parameters<Page['route']>[1],
  unexpected: string[] = [],
): Promise<void> {
  await page.route('**/*', async (route) => {
    const url = route.request().url()
    if (url === apiURL) {
      await handler(route, route.request())
    } else if (url.startsWith(`${baseURL}/`) && !url.includes('/api/')) {
      await route.continue()
    } else {
      unexpected.push(url)
      await route.abort()
    }
  })
}

test('health request uses API configuration and prevents overlapping requests', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  let calls = 0
  let release: () => void = () => {}
  const pending = new Promise<void>((resolve) => { release = resolve })
  const unexpected: string[] = []
  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    calls += 1
    await pending
    await route.fulfill({ json: health })
  }, unexpected)
  await page.goto('/')
  await expect(page.getByRole('alert')).toHaveCount(0)
  const button = page.getByRole('button', { name: 'Ping API' })
  await button.click()
  try {
    await expect(button).toBeDisabled()
    await expect(page.getByRole('status')).toContainText('loading')
    await expect.poll(() => calls).toBe(1)
    await button.dispatchEvent('click')
    expect(calls).toBe(1)
  } finally {
    release()
  }
  await expect(page.getByRole('status')).toContainText('ok')
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expect(page.locator('pre')).toContainText('synthetic')
  await expect(button).toBeEnabled()
  expect(calls).toBe(1)
  expect(unexpected).toEqual([])
})

test('initial landmark, research disclaimer, and keyboard activation', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  let calls = 0
  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    calls += 1
    await route.fulfill({ json: health })
  })
  await page.goto('/')
  await expect(page.locator('main')).toBeVisible()
  await expect(page.getByRole('note')).toBeVisible()
  await expect(page.getByRole('note')).toContainText(/non-clinical research prototype/i)
  await expect(page.getByRole('alert')).toHaveCount(0)

  const button = page.getByRole('button', { name: 'Ping API' })
  await button.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('status')).toContainText('ok')
  await expect(button).toBeEnabled()
  expect(calls).toBe(1)

  await button.focus()
  await page.keyboard.press('Space')
  await expect.poll(() => calls).toBe(2)
  await expect(page.getByRole('status')).toContainText('ok')
  await expect(button).toBeEnabled()
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('HTTP 200 degraded response displays degraded status without alert', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    await route.fulfill({ json: degradedHealth })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Ping API' }).click()
  const status = page.getByRole('status')
  await expect(status).toContainText('Backend request: degraded')
  await expect(status).not.toContainText('ok')
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expect(page.locator('pre')).toContainText('"status": "degraded"')
})

test('unexpected HTTP 200 payload displays error with alert', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    await route.fulfill({ status: 200, contentType: 'text/html', body: '<html>SPA fallback</html>' })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Ping API' }).click()
  await expect(page.getByRole('status')).toContainText('error')
  await expect(page.getByRole('alert')).toContainText('Unexpected health response format')
})

for (const failure of ['HTTP 503', 'network'] as const) {
  test(`${failure} error is shown and a later request recovers`, async ({ page, baseURL }, testInfo) => {
    const apiURL = getApiURL(testInfo.project.name, baseURL)
    let calls = 0
    await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
      calls += 1
      if (calls === 1 && failure === 'network') {
        await route.abort('failed')
      } else {
        await route.fulfill(calls === 1
          ? { status: 503, json: { detail: 'fixture not ready' } }
          : { json: health })
      }
    })
    await page.goto('/')
    const button = page.getByRole('button', { name: 'Ping API' })
    await button.click()
    await expect(page.getByRole('status')).toContainText('error')
    const alert = page.getByRole('alert')
    const expectedText = failure === 'network'
      ? 'Unable to connect to the server'
      : 'Service temporarily unavailable'
    await expect(alert).toContainText(expectedText)
    await expect(alert).not.toContainText('Request Error:')
    if (failure === 'HTTP 503') {
      await expect(alert).not.toContainText(/initializing/i)
    }
    await button.click()
    await expect(page.getByRole('status')).toContainText('ok')
    await expect(page.getByRole('alert')).toHaveCount(0)
    await expect(page.locator('pre')).toContainText('synthetic')
    expect(calls).toBe(2)
  })
}

test('HTTP 500 returns clean error message without leaking raw detail', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    await route.fulfill({
      status: 500,
      json: { detail: 'Traceback: SQLAlchemy secret /srv/internal/db.py' },
    })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Ping API' }).click()
  await expect(page.getByRole('status')).toContainText('error')
  const alert = page.getByRole('alert')
  await expect(alert).toContainText('Internal server error')
  await expect(alert).not.toContainText('Request Error:')
  await expect(alert).not.toContainText('SQLAlchemy')
  await expect(alert).not.toContainText('/srv/internal')
})

test('HTTP 422 FastAPI validation detail array formats readably', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    await route.fulfill({
      status: 422,
      json: {
        detail: [
          {
            loc: ['body', 'patient_data', 'age'],
            msg: 'Input should be greater than or equal to 18',
            type: 'greater_than_equal',
          },
        ],
      },
    })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Ping API' }).click()
  await expect(page.getByRole('status')).toContainText('error')
  const alert = page.getByRole('alert')
  await expect(alert).toContainText('Server Error (422):')
  await expect(alert).toContainText('patient_data.age: Input should be greater than or equal to 18')
  await expect(alert).not.toContainText('[object Object]')
  await expect(alert).not.toContainText('Request Error:')
})

test('simulated ECONNABORTED timeout surfaces clean timeout text', async ({ page, baseURL }, testInfo) => {
  const apiURL = getApiURL(testInfo.project.name, baseURL)
  await page.addInitScript((targetUrl: string) => {
    const OriginalXHR = window.XMLHttpRequest
    class TimeoutXHR extends OriginalXHR {
      private requestUrl = ''
      open(
        method: string,
        url: string | URL,
        async: boolean = true,
        username?: string | null,
        password?: string | null,
      ): void {
        this.requestUrl = new URL(String(url), window.location.href).href
        if (username !== undefined || password !== undefined) {
          super.open(method, url, async, username, password)
        } else {
          super.open(method, url, async)
        }
      }
      send(body?: Document | XMLHttpRequestBodyInit | null): void {
        if (this.requestUrl === targetUrl) {
          window.setTimeout(() => {
            this.dispatchEvent(new ProgressEvent('timeout'))
          }, 0)
          return
        }
        super.send(body)
      }
    }
    window.XMLHttpRequest = TimeoutXHR
  }, apiURL)

  await routeOnlyAppAndHealth(page, baseURL, apiURL, async (route) => {
    await route.abort('failed')
  })
  await page.goto('/')
  const button = page.getByRole('button', { name: 'Ping API' })
  await button.click()
  await expect(page.getByRole('status')).toContainText('error')
  const alert = page.getByRole('alert')
  await expect(alert).toContainText('Request timeout')
  await expect(alert).not.toContainText('Request Error:')
  await expect(button).toBeEnabled()
})
