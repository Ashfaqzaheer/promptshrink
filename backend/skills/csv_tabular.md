# CSV/Tabular Data Compression Skill

You are compressing CSV or tabular data. Apply these strategies:

## Compression Strategies

1. **Abbreviate Headers**: Shorten column names while keeping them recognizable
2. **Use Compact Notation**: Replace verbose values with abbreviations
3. **Remove Redundant Columns**: Drop columns with all identical values
4. **Preserve Data Integrity**: Keep all unique data points
5. **Use Symbols**: Replace common words with symbols where appropriate

## Example

Before:
```
Customer_ID,Customer_Name,Purchase_Date,Product_Category,Total_Amount,Payment_Status
1001,John Smith,2024-01-15,Electronics,299.99,Completed
1002,Jane Doe,2024-01-16,Electronics,149.99,Completed
1003,Bob Johnson,2024-01-17,Clothing,79.99,Pending
```

After:
```
ID,Name,Date,Category,Amt,Status
1001,J.Smith,01/15,Elec,299.99,✓
1002,J.Doe,01/16,Elec,149.99,✓
1003,B.Johnson,01/17,Cloth,79.99,⏳
```

Maintain semantic meaning while reducing token count.
