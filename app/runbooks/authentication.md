# Authentication and authorization errors
Signals: HTTP 401, HTTP 403, invalid token, expired token, access denied, authentication failure, unauthorized.
Verify token expiry, audience and issuer; inspect permission policy and recent configuration changes. Never log tokens or disable authorization as a workaround.
