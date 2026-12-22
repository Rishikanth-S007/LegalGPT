import { ApiError, normalizeAnswer, postJson } from './api';

const ok = (body) => ({ ok: true, status: 200, json: async () => body });
const status = (code, body = {}) => ({ ok: false, status: code, json: async () => body });

test('retries 503 until the server wakes, reporting each wait', async () => {
  const f = jest.fn().mockResolvedValueOnce(status(503)).mockResolvedValueOnce(status(503)).mockResolvedValueOnce(ok({ a: 1 }));
  const waking = jest.fn();
  const out = await postJson('/x', {}, { fetchImpl: f, delays: [0, 0, 0], onWaking: waking });
  expect(out).toEqual({ a: 1 });
  expect(f).toHaveBeenCalledTimes(3);
  expect(waking.mock.calls.map((c) => c[0])).toEqual([1, 2]);
});

test('retries a dropped connection (what a sleeping Render instance looks like to fetch)', async () => {
  const f = jest.fn().mockRejectedValueOnce(new TypeError('Failed to fetch')).mockResolvedValueOnce(ok({ b: 2 }));
  expect(await postJson('/x', {}, { fetchImpl: f, delays: [0] })).toEqual({ b: 2 });
});

test('gives up after the last delay with a typed error', async () => {
  const f = jest.fn().mockResolvedValue(status(503));
  await expect(postJson('/x', {}, { fetchImpl: f, delays: [0, 0] })).rejects.toMatchObject({ name: 'ApiError', status: 503 });
  expect(f).toHaveBeenCalledTimes(3);
});

test('does not retry a 4xx and surfaces the server detail', async () => {
  const f = jest.fn().mockResolvedValue(status(422, { detail: 'too short' }));
  await expect(postJson('/x', {}, { fetchImpl: f, delays: [0, 0] })).rejects.toMatchObject({ message: 'too short', status: 422 });
  expect(f).toHaveBeenCalledTimes(1);
});

test('an aborted search stops quietly instead of retrying', async () => {
  const ctrl = new AbortController();
  const f = jest.fn().mockImplementation(() => {
    ctrl.abort();
    return Promise.reject(new DOMException('Aborted', 'AbortError'));
  });
  await expect(postJson('/x', {}, { fetchImpl: f, delays: [0, 0], signal: ctrl.signal })).rejects.toMatchObject({ name: 'AbortError' });
  expect(f).toHaveBeenCalledTimes(1);
});

test('normalizeAnswer reads match_score only and ignores confidence', () => {
  const a = normalizeAnswer({ structured_data: { applicable_law: 'x' }, category: 'Theft/Robbery', match_score: 0.86, confidence: 0.1, low_confidence: true, generated_by: 'llm', language_served: 'hi' });
  expect(a).toMatchObject({ matchScore: 0.86, lowConfidence: true, generatedBy: 'llm', languageServed: 'hi', category: 'Theft/Robbery' });
  expect(a.confidence).toBeUndefined();
  expect(normalizeAnswer({}).matchScore).toBeNull();
});

test('ApiError carries its status', () => {
  expect(new ApiError('m', 500).status).toBe(500);
});
