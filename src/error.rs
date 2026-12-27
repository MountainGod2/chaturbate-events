use std::time::Duration;
use thiserror::Error;

#[derive(Debug, Error)]
pub enum Error {
    #[error("Request timed out")]
    Timeout,
    #[error("Network failure")]
    Network,
    #[error("Response exceeds configured limit")]
    Oversize,
    #[error("HTTP {0}")]
    Http(u16, Option<Duration>),
}

impl From<reqwest::Error> for Error {
    fn from(err: reqwest::Error) -> Self {
        if err.is_timeout() {
            Self::Timeout
        } else {
            Self::Network
        }
    }
}
