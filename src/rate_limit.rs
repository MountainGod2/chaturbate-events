use std::time::Duration;
use tokio::{
    sync::Mutex,
    time::{Instant, sleep_until},
};

#[derive(Default)]
pub struct Pacer(Mutex<Option<Instant>>);

impl Pacer {
    pub async fn wait(&self) {
        let mut next = self.0.lock().await;
        if let Some(deadline) = *next {
            sleep_until(deadline).await;
        }
        *next = Some(Instant::now() + Duration::from_millis(31));
    }

    pub async fn defer(&self, delay: Duration) {
        let mut next = self.0.lock().await;
        if let Some(deadline) = Instant::now().checked_add(delay) {
            *next = Some(next.map_or(deadline, |old| old.max(deadline)));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test(start_paused = true)]
    async fn cancelling_a_wait_does_not_discard_a_longer_deadline() {
        let pacer = Pacer::default();
        pacer.wait().await;
        let start = Instant::now();
        pacer.defer(Duration::from_secs(60)).await;
        pacer.defer(Duration::from_secs(5)).await;
        assert!(
            tokio::time::timeout(Duration::from_secs(1), pacer.wait())
                .await
                .is_err()
        );
        pacer.wait().await;
        assert_eq!(start.elapsed(), Duration::from_secs(60));
    }
}
