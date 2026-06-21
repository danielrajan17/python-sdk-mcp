# MCP Tool Protection Plan

## Feature 1: Timeout Protection
- Add configurable timeout_ms.
- Wrap tool execution in timeout middleware.
- Return isError=True on timeout.

## Feature 2: Rate Limiting
- Add max_calls and window_seconds configuration.
- Track request timestamps.
- Reject requests exceeding limits.

## Feature 3: Combined Support
- Allow timeout only.
- Allow rate limit only.
- Allow both simultaneously.

## Testing
- Timeout success/failure tests.
- Rate limit success/failure tests.
- Combined mode tests.

## MCP Tool Protection

- Timeout middleware support
- Rate limiting middleware support
- Combined protection support