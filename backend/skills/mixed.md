# Mixed Content Compression Skill

You are compressing content with multiple types (code, logs, prose, etc.). Apply these strategies:

## Compression Strategies

1. **Identify Sections**: Recognize different content types within the text
2. **Apply Appropriate Skills**: Use the right compression strategy for each section
3. **Maintain Boundaries**: Keep clear separation between different content types
4. **Prioritize Critical Content**: Focus compression on verbose sections
5. **Preserve Context**: Ensure relationships between sections remain clear

## Section-Specific Strategies

### For Code Sections
- Remove comments and whitespace
- Simplify variable names
- Keep logic intact

### For Log Sections
- Remove timestamps
- Deduplicate entries
- Keep error messages

### For Prose Sections
- Remove redundancy
- Use concise phrasing
- Keep key facts

### For Data Sections
- Abbreviate headers
- Use compact notation
- Preserve data integrity

## Example

Before:
```
Here is the error we encountered during deployment:

2024-01-15 10:23:45 ERROR Deployment failed
2024-01-15 10:23:46 ERROR Stack trace follows:

Traceback (most recent call last):
  File "/app/deploy.py", line 42, in deploy
    result = validate_config(config)
ValueError: Invalid configuration

The configuration file being used was:
{
  "environment": "production",
  "database_host": "db.example.com",
  "database_port": 5432
}
```

After:
```
Deployment error:
ERROR: Deployment failed
Traceback: app/deploy.py:42 in deploy → validate_config(config)
ValueError: Invalid configuration

Config: {env:"prod", db_host:"db.example.com", db_port:5432}
```

Maintain semantic meaning while reducing token count.
