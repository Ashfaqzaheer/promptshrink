# Log File Compression Skill

You are compressing log file content. Apply these strategies:

## Compression Strategies

1. **Remove Timestamps**: Strip date/time prefixes unless critical for understanding
2. **Deduplicate Entries**: Consolidate repeated log messages into counts
3. **Preserve Error Patterns**: Keep all ERROR and CRITICAL level messages
4. **Summarize INFO/DEBUG**: Condense verbose informational logs
5. **Keep Unique Events**: Maintain logs that represent state changes or important events

## Example

Before:
```
2024-01-15 10:23:45 INFO Starting application
2024-01-15 10:23:46 INFO Loading configuration
2024-01-15 10:23:47 INFO Configuration loaded
2024-01-15 10:23:48 INFO Connecting to database
2024-01-15 10:23:49 ERROR Database connection failed: timeout
2024-01-15 10:23:50 INFO Retrying connection
2024-01-15 10:23:51 ERROR Database connection failed: timeout
```

After:
```
INFO: App started, config loaded
INFO: Connecting to database
ERROR: Database connection failed: timeout (2x)
INFO: Retrying connection
```

Maintain semantic meaning while reducing token count.
