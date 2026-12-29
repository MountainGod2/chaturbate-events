use std::time::{Duration, SystemTime};

#[derive(Clone, Copy)]
pub struct Retry {
    pub retries: u8,
    pub initial: f64,
    pub max: f64,
    pub multiplier: f64,
    pub jitter: bool,
}

impl Retry {
    pub fn delay(self, attempt: u8) -> Duration {
        let delay = (self.initial * self.multiplier.powi(attempt.into())).min(self.max);
        let factor = if self.jitter {
            rand::random_range(0.5..=1.0)
        } else {
            1.0
        };
        Duration::from_secs_f64(delay * factor)
    }
}

pub fn retry_after(raw: &str) -> Option<Duration> {
    if !raw.is_empty() && raw.bytes().all(|byte| byte.is_ascii_digit()) {
        // A valid delay beyond u64 exceeds every supported cooldown budget.
        let seconds = raw.parse().unwrap_or(u64::MAX);
        return Some(Duration::from_secs(seconds));
    }
    Some(
        httpdate::parse_http_date(raw)
            .ok()?
            .duration_since(SystemTime::now())
            .unwrap_or_default(),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded_delay() {
        let policy = Retry {
            retries: 3,
            initial: 1.,
            max: 3.,
            multiplier: 2.,
            jitter: false,
        };
        assert_eq!(policy.delay(1).as_secs(), 2);
        assert_eq!(policy.delay(2).as_secs(), 3);
        assert_eq!(retry_after("12").unwrap().as_secs(), 12);
        assert_eq!(
            retry_after("Thu, 01 Jan 1970 00:00:00 GMT"),
            Some(Duration::ZERO)
        );
        assert!(retry_after("bad").is_none());
    }
}
