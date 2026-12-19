# Row-Level Security (RLS) – Power BI

## Option 1 – static roles (simplest; good enough for the capstone)
Modeling ▸ Manage roles ▸ New role, table filter on `dim_origin`:

| Role | DAX filter on dim_origin |
|---|---|
| Phnom_Penh_Advisor | `[origin] = "Phnom Penh"` |
| Another_City_Advisor | `[origin] = "Another city"` |
| Rural_Advisor | `[origin] = "Rural area"` |
| Dean_All | *(no filter)* |

Test with Modeling ▸ **View as** ▸ choose a role. After publishing: Service ▸ dataset ▸ **Security** ▸ add members to each role.

## Option 2 – dynamic RLS (one role)
1. Load `security_map.csv` as table `security_map` (replace the placeholder e-mails with real accounts). Relate `security_map[origin]` → `dim_origin[origin]` is NOT needed; use the filter below.
2. Role `Dynamic_Origin`, filter on `dim_origin`:
```DAX
VAR me = USERPRINCIPALNAME ()
RETURN
    COUNTROWS ( FILTER ( security_map, security_map[user_email] = me && ( security_map[origin] = dim_origin[origin] || security_map[origin] = "*" ) ) ) > 0
```
Note: security filters flow dimension → fact only when relationships are single-direction and "Apply security filter in both directions" is OFF (default) – that is what we want here.
