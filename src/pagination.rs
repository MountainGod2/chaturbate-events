use reqwest::Url;

pub fn parse(raw: &str, local: bool) -> Option<(Url, bool)> {
    if raw.contains(['\\', '#']) || raw.chars().any(|c| c.is_whitespace() || c.is_control()) {
        return None;
    }
    let url = Url::parse(raw).ok()?;
    let testbed = match url.host_str()? {
        "eventsapi.chaturbate.com" if url.port().is_none() => false,
        "events.testbed.cb.dev" if url.port().is_none() => true,
        "127.0.0.1" if local => false,
        _ => return None,
    };
    let path = url.path().strip_suffix('/').unwrap_or(url.path());
    let fields: Vec<_> = path.split('/').collect();
    if url.scheme() != "https"
        || !url.username().is_empty()
        || url.password().is_some()
        || !matches!(fields.as_slice(), ["", "events", user, token] if !user.is_empty() && !token.is_empty())
        || raw
            .split_once("://")?
            .1
            .split_once('/')?
            .1
            .split('?')
            .next()?
            != url.path().strip_prefix('/')?
    {
        return None;
    }
    Some((url, testbed))
}

pub fn initial(mut url: Url, timeout: u8) -> Url {
    let mut query: Vec<_> = url
        .query()
        .unwrap_or_default()
        .split('&')
        .filter(|s| !s.is_empty() && s.split('=').next() != Some("timeout"))
        .map(str::to_owned)
        .collect();
    query.push(format!("timeout={timeout}"));
    url.set_query(Some(&query.join("&")));
    url
}

pub fn continuation(feed: &Url, raw: &str, local: bool) -> Option<Url> {
    let (url, _) = parse(raw, local)?;
    (url.origin() == feed.origin()
        && url.path().trim_end_matches('/') == feed.path().trim_end_matches('/'))
    .then_some(url)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn binds_cursor_to_feed() {
        let (feed, testbed) = parse(
            "https://events.testbed.cb.dev/events/u/t/?timeout=9&i=a%2Fb",
            false,
        )
        .unwrap();
        assert!(testbed);
        assert_eq!(initial(feed.clone(), 0).query(), Some("i=a%2Fb&timeout=0"));
        assert!(
            continuation(&feed, "https://events.testbed.cb.dev/events/u/t?i=9", false).is_some()
        );
        for url in [
            "https://eventsapi.chaturbate.com/events/u/t/",
            "https://events.testbed.cb.dev/events/u/z/",
            "https://events.testbed.cb.dev:8888/events/u/t/",
        ] {
            assert!(continuation(&feed, url, false).is_none());
        }
    }
}
