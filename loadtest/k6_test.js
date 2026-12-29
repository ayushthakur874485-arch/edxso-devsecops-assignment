import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 50,
  duration: '30s',
};

export default function () {
  const payload = JSON.stringify({
    prompt: 'EDXSO K-12 robotics product ad',
  });
  const params = {
    headers: {
      'Content-Type': 'application/json',
      'X-User-ID': '11111111-1111-1111-1111-111111111111',
      'Idempotency-Key': `k6-${__VU}-${__ITER}-${Date.now()}`,
    },
  };
  const res = http.post('http://localhost:8000/api/generate', payload, params);
  check(res, {
    'status is 202 or 402': (r) => r.status === 202 || r.status === 402,
  });
  sleep(1);
}
