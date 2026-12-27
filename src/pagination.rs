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
    // URL parsing can silently remove empty userinfo or normalize dot segments.
    let (authority, rest) = raw.split_once(':')?.1.strip_prefix("//")?.split_once('/')?;
    let path = rest.split('?').next()?;
    if url.scheme() != "https"
        || authority.contains('@')
        || path != url.path().strip_prefix('/')?
        || path
            .as_bytes()
            .windows(3)
            .any(|part| part.eq_ignore_ascii_case(b"%2f") || part.eq_ignore_ascii_case(b"%5c"))
    {
        return None;
    }
    let credentials = path.strip_prefix("events/")?;
    let (user, token) = credentials
        .strip_suffix('/')
        .unwrap_or(credentials)
        .split_once('/')?;
    if user.is_empty() || token.is_empty() || token.contains('/') {
        return None;
    }
    Some((url, testbed))
}

pub fn initial(mut url: Url, timeout: u8) -> Url {
    // Match decoded keys like page_deadline, retaining the exact wire encoding
    // of all other parameters. query_pairs skips empty fields.
    let mut query = String::new();
    let fields = url
        .query()
        .unwrap_or_default()
        .split('&')
        .filter(|s| !s.is_empty());
    for (field, (key, _)) in fields.zip(url.query_pairs()) {
        if key != "timeout" {
            query.push_str(field);
            query.push('&');
        }
    }
    query.push_str("timeout=");
    query.push_str(&timeout.to_string());
    url.set_query(Some(&query));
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
