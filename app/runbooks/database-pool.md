# Database connection pool exhaustion
Signals: database connection timeout, connection pool exhausted, too many connections, SQL connection refused.
Check pool utilization, active sessions, connection wait time and database CPU. Review recent deployments for connection leaks and slow queries. Confirm database health before tuning pool limits; increasing connections blindly can worsen overload.
