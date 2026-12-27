//! Private Python bindings. No raw network error crosses this boundary.
#![forbid(unsafe_code)]
mod client;
mod error;
mod pagination;
mod rate_limit;
mod retry;

use client::Reader;
use error::Error;
use pyo3::{
    exceptions::{PyOSError, PyTimeoutError, PyValueError},
    prelude::*,
    types::PyBytes,
};
use reqwest::{Client, Url, redirect::Policy};
use secrecy::SecretString;
use std::{sync::Arc, time::Duration};

#[pyclass(module = "chaturbate_events._native")]
struct Transport {
    reader: Arc<Reader>,
    cursor: Option<Url>,
    local: bool,
    #[pyo3(get)]
    is_testbed: bool,
}

#[pymethods]
impl Transport {
    #[new]
    #[pyo3(signature=(raw, timeout, policy, root=None, *, limits))]
    fn new(
        raw: &str,
        timeout: u8,
        policy: (u8, f64, f64, f64, bool),
        root: Option<&[u8]>,
        limits: (usize, u64),
    ) -> PyResult<Self> {
        let (max_bytes, max_retry_after) = limits;
        let local = root.is_some();
        let (feed, is_testbed) = pagination::parse(raw, local)
            .ok_or_else(|| PyValueError::new_err("Invalid Events API URL"))?;
        let (retries, initial, max, multiplier, jitter) = policy;
        let mut builder = Client::builder()
            .https_only(true)
            .redirect(Policy::none())
            .retry(reqwest::retry::never())
            .no_proxy()
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(u64::from(timeout) + 15))
            .user_agent(concat!("chaturbate-events/", env!("CARGO_PKG_VERSION")));
        if let Some(pem) = root {
            builder = builder.add_root_certificate(
                reqwest::Certificate::from_pem(pem)
                    .map_err(|_| PyValueError::new_err("Invalid test certificate"))?,
            );
        }
        let client = builder
            .build()
            .map_err(|_| PyOSError::new_err("Could not initialize HTTPS"))?;
        Ok(Self {
            reader: Arc::new(Reader {
                client,
                retry: retry::Retry {
                    retries,
                    initial,
                    max,
                    multiplier,
                    jitter,
                },
                pacer: Default::default(),
                max_bytes,
                max_retry_after: Duration::from_secs(max_retry_after),
            }),
            cursor: Some(pagination::initial(feed, timeout)),
            local,
            is_testbed,
        })
    }

    // Each new URL must match the current origin and account path. This
    // preserves the initial binding across any number of successful pages.
    fn advance(&mut self, raw: &str) -> bool {
        let Some(next) = pagination::continuation(self.current(), raw, self.local) else {
            return false;
        };
        self.clear_cursor();
        self.cursor = Some(next);
        true
    }

    fn fetch<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let url = self.current().clone();
        let reader = self.reader.clone();
        pyo3_async_runtimes::tokio::future_into_py(py, async move {
            match reader.get(url).await {
                Ok(body) => Ok((
                    200u16,
                    None,
                    Python::attach(|py| PyBytes::new(py, &body).unbind()),
                )),
                Err(Error::Http(status, delay)) => Ok((
                    status,
                    delay.map(|d| d.as_secs_f64()),
                    Python::attach(|py| PyBytes::new(py, &[]).unbind()),
                )),
                Err(Error::Timeout) => Err(PyTimeoutError::new_err("Feed request timed out")),
                Err(Error::Network) => Err(PyOSError::new_err("Feed request failed")),
                Err(Error::Oversize) => Err(PyValueError::new_err("Oversized response")),
            }
        })
    }
}

impl Transport {
    fn current(&self) -> &Url {
        self.cursor.as_ref().expect("cursor exists until drop")
    }

    fn clear_cursor(&mut self) {
        if let Some(url) = self.cursor.take() {
            drop(SecretString::from(String::from(url)));
        }
    }
}

impl Drop for Transport {
    fn drop(&mut self) {
        self.clear_cursor();
    }
}

#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<Transport>()
}
