# Vantage Retain — Solution Design

**Customer:** Vantage Retail Systems  
**Case Study:** Churn Risk Flagging  
**Version:** V1

## 1. Problem Statement

Vantage Retail Systems provides inventory management software
to mid-sized retailers. The company tracks the number of times
each customer account logs into its software every week.

Currently, the Customer Success team often discovers that a
customer is planning to leave only when they decide not to
renew their subscription. By this time, it becomes difficult
to understand their concerns, resolve their problems and retain
them.

A decrease in weekly logins may indicate that a customer is
losing interest or facing difficulties with the product.
However, not every decrease means that a customer is planning
to leave. Temporary inactivity, holidays, normal usage changes
and onboarding activity must also be considered.

Our solution aims to analyze weekly login history, identify
significant and sustained decreases in usage, explain why
accounts are flagged, and help the Customer Success team
prioritize customers who need attention.

The goal is to identify early signs of disengagement rather
than predict with certainty whether a customer will leave.

## 2. Assumptions

- Weekly login records are ordered from oldest to newest.
- Records represent consecutive and completed weeks.
- At least eight weeks of history are required for standard
  risk assessment.
- Each account is compared against its own historical usage.
- A zero login count represents no recorded activity.
- Missing data is not treated as zero usage.
- Subscription plans are displayed for reference but do not
  directly influence risk classification.
- Login activity indicates engagement but does not prove churn.
- The selected thresholds are initial business assumptions
  and can be adjusted based on customer feedback.

## 3. Risk Detection Method

The system uses a rule-based approach combining percentage
decline, absolute decline and sustained low usage.

### 3.1 Baseline and Recent Usage

The latest eight weeks are divided into two periods:

- Baseline period: Previous four weeks.
- Recent period: Latest four weeks.

The average login count is calculated for both periods.

Using averages instead of individual weekly counts reduces
the impact of temporary usage fluctuations.

### 3.2 Percentage Decline

Percentage decline measures how much customer usage has
decreased compared with its historical average.

Decline (%) =
((Baseline Average - Recent Average) / Baseline Average) × 100

A positive value represents declining usage, while a negative
value represents increasing usage.

### 3.3 Absolute Decline

Absolute decline measures the actual reduction in average
weekly logins.

Absolute Decline = Baseline Average - Recent Average

A minimum absolute decline of two average weekly logins is
required for High Risk classification.

This prevents small changes in low-usage accounts from
creating disproportionately large risk warnings.

For example, a decrease from two logins to one represents
a 50% decline, but only one fewer login per week.

### 3.4 Sustained Low Usage

A significant decline should not automatically mean that an
account is at high risk.

The system calculates a low-usage threshold:

Low Usage Threshold = Baseline Average × 0.70

If at least three of the latest four weeks have login counts
at or below this threshold, the decline is considered sustained.

This helps distinguish persistent disengagement from temporary
drops caused by holidays, leave or business interruptions.

### 3.5 Independent Inactivity Warning

If an account records zero logins during its latest two
consecutive weeks, the system generates an inactivity warning.

This warning applies independently of the standard risk
classification, including accounts with insufficient history
or a zero baseline.

The Customer Success team is advised to contact the customer
and verify whether there is an engagement or tracking issue.

## 4. Risk Classification

| Status | Decision Rule |
|---|---|
| Healthy | Percentage decline below 15% |
| Watch | Decline of at least 15%, but not meeting all High Risk conditions |
| High Risk | Decline of at least 30%, absolute decline of at least 2, and at least 3 low-usage weeks |
| Insufficient History | Fewer than 8 weeks of usage data |
| Manual Review | Baseline average is zero |

High Risk requires all three conditions to be satisfied.

The inactivity warning is displayed separately and can increase
the priority of customer outreach regardless of the risk status.

Healthy means that no significant decline was detected under
the current rules. It does not guarantee customer satisfaction.

### Default Configuration

| Parameter | Default Value |
|---|---|
| Minimum history | 8 weeks |
| Baseline window | 4 weeks |
| Recent window | 4 weeks |
| Watch threshold | 15% |
| High Risk threshold | 30% |
| Low-usage threshold | 70% of baseline |
| Sustained low usage | 3 out of 4 weeks |
| Minimum absolute decline | 2 average weekly logins |
| Inactivity warning | 2 consecutive zero-login weeks |

## 5. Handling Edge Cases

| Scenario | System Behaviour |
|---|---|
| New account with fewer than 8 weeks | Mark as Insufficient History and monitor onboarding |
| New account with two consecutive zero-login weeks | Show Insufficient History with an inactivity warning |
| Zero baseline and positive recent usage | Manual Review; explain that activity has resumed |
| Both baseline and recent usage are zero | Manual Review with inactivity warning |
| Positive baseline and zero recent usage | Calculate 100% decline and apply risk rules; also show inactivity warning |
| Temporary usage drop | Avoid High Risk unless sustained decline conditions are satisfied |
| Small login counts with large percentage decline | Use absolute decline to prevent excessive risk classification |
| Customer recovering after a decline | Show recent recovery while continuing to apply the existing risk rules |
| Stable or increasing usage | Healthy under the standard trend rules |
| Missing or null login values | Reject invalid data instead of assuming zero |
| Negative or non-integer login counts | Reject invalid data |
| Duplicate account IDs | Display validation error |
| Empty login history | Insufficient History |
| Empty or malformed JSON dataset | Display a clear error message |
| Exactly 15% decline | Watch |
| Exactly 30% decline | High Risk if all other conditions are satisfied |
| Seasonal usage changes | Flag observed behaviour and recommend human review |

Percentage decline is not calculated when the baseline is zero,
since division by zero is undefined.

The system cannot determine whether inactivity is caused by
leave, holidays, technical problems or actual disengagement.
Human review is therefore important.

## 6. Proposed System Architecture

```text
              Weekly Login JSON
                      |
                      v
              Input Validation
                      |
                      v
              History and Inactivity Check
                      |
                      v
              Usage Analysis Engine
              - Average comparison
              - Percentage decline
              - Absolute decline
              - Sustained low usage
                      |
                      v
              Risk Classification
              and Explanation
                      |
                      v
              Customer Dashboard
                      |
                      v
              Customer Success Team
```

The application follows a modular monolithic architecture.

All components run within a single application, but each module
has a separate responsibility.

The risk engine is independent of the user interface, allowing
it to be tested separately and reused in future applications.

## 7. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Risk calculation and business logic |
| Streamlit | Interactive customer dashboard |
| Pandas | Data processing and tabular results |
| Plotly | Interactive usage charts |
| JSON | Customer usage data |
| Pytest | Automated testing |
| Git and GitHub | Version control |
| Microsoft Azure | Cloud deployment |

The provided starter utility, churn_utils.py, will be reused
and improved wherever possible.

The existing percentage-change calculation will be extended
to handle insufficient history, zero baseline values,
input validation and detailed risk classifications.

## 8. Core Functionalities

### Customer Health Dashboard

- Display the total number of customer accounts.
- Show the number of Healthy, Watch and High Risk accounts.
- Separately display accounts with insufficient history
  or requiring manual review.
- Highlight accounts with inactivity warnings.

### Customer Priority List

- Display customer name, account ID and subscription plan.
- Display baseline average and recent average.
- Display percentage decline and risk classification.
- Prioritize High Risk accounts and inactivity warnings.
- Rank remaining flagged accounts by decline severity.

### Individual Customer Analysis

- Display historical weekly login trends.
- Show baseline and recent usage periods.
- Explain the reason behind the risk classification.
- Display the number of sustained low-usage weeks.
- Highlight recent inactivity or recovery.
- Provide a recommended next action.

### Additional Features

If implementation time permits:

- Upload an updated JSON dataset.
- Search and filter customer accounts.
- Configure risk thresholds.
- Download the risk assessment report as CSV.
- Replay historical data to identify when an account
  would have first been flagged.

## 9. Recommended Customer Actions

| Status or Warning | Recommended Action |
|---|---|
| Healthy | Continue regular monitoring |
| Watch | Check customer engagement and investigate the decline |
| High Risk | Prioritize customer outreach |
| Insufficient History | Monitor customer onboarding |
| Manual Review | Investigate usage history manually |
| Inactivity Warning | Contact the customer and verify usage tracking |
| Recovery Observed | Continue monitoring before removing the warning |

The application supports human decision-making rather than
automatically making decisions on behalf of the Customer
Success team.

## 10. Security and Privacy

- Validate the structure and contents of input data.
- Reject invalid login counts and duplicate account IDs.
- Limit uploaded file sizes and record counts if uploads
  are supported.
- Avoid storing uploaded customer data permanently.
- Avoid exposing customer information in application logs.
- Avoid sending customer data to external AI services.
- Keep credentials and secrets outside the source code.
- Sanitize text fields when exporting CSV reports.
- Use only synthetic customer data for the public demonstration.

Authentication, role-based access control and secure data
storage would be required before using real customer data.

## 11. Testing and Verification

Automated tests will verify the risk engine independently
of the dashboard.

The following scenarios will be tested:

- Stable and increasing customer usage.
- Moderate and severe usage decline.
- Temporary usage fluctuations.
- Sustained low usage.
- Insufficient customer history.
- Zero baseline with resumed activity.
- Complete customer inactivity.
- Small absolute decline with large percentage decline.
- Customer recovery after sustained decline.
- Exact classification thresholds.
- Missing, negative and invalid login counts.
- Duplicate account IDs and malformed JSON.

### Expected Results on the Provided Dataset

| Customer | Expected Classification |
|---|---|
| Northwind Traders | High Risk |
| Cascade Meridian | High Risk |
| Harborview Inc | Watch |
| Bluepeak Corp | Healthy |
| Solace Digital | Healthy |
| Choppy Retail Co | Healthy |
| Fresh Startup Co | Insufficient History |
| New Signup LLC | Insufficient History |

These expected results will be used to verify the implementation.

They represent classifications under our selected rules,
not confirmed customer churn outcomes.

The complete workflow will also be manually verified after
cloud deployment.

## 12. Operability and Reliability

- Display meaningful error messages instead of crashing.
- Maintain basic operational logs.
- Keep dependencies minimal and record their versions.
- Document installation, startup and testing commands.
- Deploy the application as a single cloud service.
- Reload the bundled dataset after application restarts.
- Avoid mandatory external API dependencies.
- Keep uploaded data temporary if uploads are implemented.

The risk engine will process each account independently,
making it easier to maintain, test and improve.

For larger datasets, performance will be measured before
introducing additional infrastructure.

## 13. Design Decisions and Trade-offs

| Decision | Reason | Trade-off |
|---|---|---|
| Rule-based analysis | Simple and explainable | Thresholds require business validation |
| Four-week averages | Reduce temporary fluctuations | May delay sudden decline detection |
| Eight-week minimum | Provides comparable history | New accounts cannot receive standard assessment immediately |
| Sustained low-usage check | Reduces unnecessary High Risk warnings | May delay some genuine warnings |
| Absolute decline check | Reduces misleading percentage changes | May understate risk for small accounts |
| JSON data source | Sufficient for the current dataset | Limited persistent storage capabilities |
| Streamlit | Fast development and deployment | Less UI flexibility |
| Single application | Simple to maintain and deploy | Limited independent component scaling |

Machine learning is not included because the current dataset
does not contain confirmed churn outcomes.

A simple rule-based system is more transparent, easier to
verify and appropriate for the current customer requirement.

## 14. Known Limitations

- Login counts alone cannot explain customer behaviour.
- Holidays and seasonal changes may affect usage.
- Slowly declining accounts may not cross the selected
  thresholds.
- A continuously low but stable account may not trigger
  a standard decline warning.
- The dataset does not contain calendar dates.
- Missing weeks and data freshness cannot be independently
  verified.
- The system does not know subscription renewal dates.
- The chosen thresholds have not been validated against
  actual customer churn outcomes.
- The system identifies potential churn risk, not actual
  churn probability.

## 15. Future Improvements

With additional time, data and budget:

- Analyze longer usage periods to detect gradual declines.
- Validate risk thresholds using customer feedback and
  confirmed churn outcomes.
- Introduce separate engagement rules for new customers.
- Include calendar dates, holidays and seasonal patterns.
- Include feature usage, support tickets, customer feedback
  and subscription renewal information.
- Store customer records and risk history in PostgreSQL.
- Automatically process updated usage data every week.
- Send notifications for newly flagged customers.
- Integrate with existing CRM systems.
- Introduce authentication, access controls and audit logs.
- Measure performance and optimize processing for larger
  customer datasets.

## Conclusion

Vantage Retain provides a simple, reliable and explainable
early-warning system for customer churn risk.

By combining historical usage comparisons, percentage decline,
absolute decline, sustained low usage and inactivity warnings,
the system helps the Customer Success team identify accounts
that require attention.

The solution prioritizes correctness, security, testability,
maintainability and clear explanations while remaining simple
enough to implement within the available time.