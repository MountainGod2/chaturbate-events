use crate::{
    error::Error,
    rate_limit::Pacer,
    retry::{Retry, retry_after},
};
use reqwest::{Client, Url, header::RETRY_AFTER};
use std::time::Duration;

pub struct Reader {
    pub client: Client,
    pub retry: Retry,
    pub pacer: Pacer,
    pub max_bytes: usize,
    pub max_retry_after: Duration,
}

fn page_deadline(url: &Url) -> Option<Duration> {
    let (_, value) = url.query_pairs().find(|(name, _)| name == "timeout")?;
    let wait = value.parse::<u8>().ok()?;
    (wait <= 90).then(|| Duration::from_secs(u64::from(wait) + 15))
}

impl Reader {
    async fn once(&self, url: Url) -> Result<Vec<u8>, Error> {
        let deadline = page_deadline(&url);
        let mut request = self.client.get(url);
        if let Some(duration) = deadline {
            request = request.timeout(duration);
        }
        let mut response = request.send().await?;
        let status = response.status().as_u16();
        if status != 200 {
            let delay = response
                .headers()
                .get(RETRY_AFTER)
                .and_then(|v| v.to_str().ok())
                .and_then(retry_after);
            return Err(Error::Http(status, delay));
        }
        if response
            .content_length()
            .is_some_and(|n| n > self.max_bytes as u64)
        {
            return Err(Error::Oversize);
        }
        let mut body = Vec::new();
        while let Some(chunk) = response.chunk().await? {
            if chunk.len() > self.max_bytes - body.len() {
                return Err(Error::Oversize);
            }
            body.extend_from_slice(&chunk);
        }
        Ok(body)
    }

    pub async fn get(&self, url: Url) -> Result<Vec<u8>, Error> {
        let mut attempt = 0;
        loop {
            self.pacer.wait().await;
            let error = match self.once(url.clone()).await {
                Ok(body) => return Ok(body),
                Err(error) => error,
            };
            if !self.schedule_retry(&error, attempt).await {
                return Err(error);
            }
            attempt += 1;
        }
    }

    async fn schedule_retry(&self, error: &Error, attempt: u8) -> bool {
        let after = match error {
            Error::Http(408 | 429 | 500 | 502 | 503 | 504, after) => *after,
            Error::Network | Error::Timeout => None,
            _ => return false,
        };
        let retry = attempt < self.retry.retries;
        if let Some(delay) = after {
            if delay > self.max_retry_after {
                return false;
            }
            // Server cooldowns apply to the next call even after automatic retries end.
            self.pacer.defer(delay).await;
        } else if retry {
            self.pacer.defer(self.retry.delay(attempt)).await;
        }
        retry
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use wiremock::{Mock, MockServer, ResponseTemplate, matchers::method};

    #[test]
    fn continuation_wait_is_bounded() {
        for (query, expected) in [
            ("timeout=0", Some(15)),
            ("i=a&timeout=45", Some(60)),
            ("timeout=90", Some(105)),
            ("timeout=91", None),
            ("timeout=bad", None),
            ("i=1", None),
        ] {
            let url = Url::parse(&format!("https://example.org/?{query}")).unwrap();
            assert_eq!(page_deadline(&url), expected.map(Duration::from_secs));
        }
    }

    #[tokio::test]
    async fn retries_only_transient_gets() {
        for (status, expected) in [(401, 1), (501, 1), (503, 3), (429, 3)] {
            let server = MockServer::start().await;
            Mock::given(method("GET"))
                .respond_with(ResponseTemplate::new(status))
                .expect(expected)
                .mount(&server)
                .await;
            let reader = Reader {
                client: Client::builder().no_proxy().build().unwrap(),
                retry: Retry {
                    retries: 2,
                    initial: 0.,
                    max: 0.,
                    multiplier: 1.,
                    jitter: false,
                },
                pacer: Pacer::default(),
                max_bytes: 1024,
                max_retry_after: Duration::from_secs(86400),
            };

            assert!(
                matches!(reader.get(server.uri().parse().unwrap()).await,Err(Error::Http(code, _)) if code == status)
            );
        }
    }

    #[tokio::test]
    async fn reports_timeout_without_retrying_when_disabled() {
        let server = MockServer::start().await;
        Mock::given(method("GET"))
            .respond_with(ResponseTemplate::new(200).set_delay(Duration::from_secs(2)))
            .mount(&server)
            .await;
        let reader = Reader {
            client: Client::builder()
                .no_proxy()
                .timeout(Duration::from_millis(100))
                .build()
                .unwrap(),
            retry: Retry {
                retries: 0,
                initial: 0.,
                max: 0.,
                multiplier: 1.,
                jitter: false,
            },
            pacer: Pacer::default(),
            max_bytes: 1024,
            max_retry_after: Duration::from_secs(86400),
        };
        assert!(matches!(
            reader.get(server.uri().parse().unwrap()).await,
            Err(Error::Timeout)
        ));
    }

    fn timed_reader(retries: u8) -> Reader {
        Reader {
            client: Client::builder().no_proxy().build().unwrap(),
            retry: Retry {
                retries,
                initial: 1.,
                max: 3.,
                multiplier: 2.,
                jitter: false,
            },
            pacer: Pacer::default(),
            max_bytes: 1024,
            max_retry_after: Duration::from_secs(86400),
        }
    }

    #[tokio::test(start_paused = true)]
    async fn exponential_backoff_stops_at_the_budget() {
        let reader = timed_reader(3);
        reader.pacer.wait().await;
        for (attempt, milliseconds) in [(0, 1000), (1, 2000), (2, 3000), (3, 31)] {
            let start = tokio::time::Instant::now();
            assert_eq!(
                reader.schedule_retry(&Error::Network, attempt).await,
                attempt < 3
            );
            reader.pacer.wait().await;
            assert_eq!(start.elapsed(), Duration::from_millis(milliseconds));
        }
    }

    #[tokio::test(start_paused = true)]
    async fn no_retries_still_respects_server_cooldown() {
        let reader = timed_reader(0);
        reader.pacer.wait().await;
        let start = tokio::time::Instant::now();
        assert!(!reader.schedule_retry(&Error::Timeout, 0).await);
        reader.pacer.wait().await;
        assert_eq!(start.elapsed(), Duration::from_millis(31));
        let hour = Duration::from_secs(3600);
        let start = tokio::time::Instant::now();
        assert!(
            !reader
                .schedule_retry(&Error::Http(429, Some(hour)), 0)
                .await
        );
        reader.pacer.wait().await;
        assert_eq!(start.elapsed(), hour);
    }
}
