# MCP experiment 20261230_141004_mospi

## Setup

| item | value |
|---|---|
| timestamp | 2026-12-30T14:10:05 |
| os | Windows-11-10.0.26300-SP0 |
| cpu | Intel64 Family 6 Model 140 Stepping 1, GenuineIntel |
| cpu_count | 4 |
| python | 3.13.7 |
| ram_gb | 15.7 |
| llama-cpp-python | 0.3.38 |
| fastmcp | 4.2.9 |
| mcp | 2.4.1 |
| server | mospi |
| n_ctx | 16384 |
| threads | 2 |
| temperature | 0.0 |
| seed | 42 |
| max_tokens | 512 |
| max_steps | 6 |
| max_result_chars | 4000 |
| max_desc_chars | None |
| no_think | False |
| tools | 4 (12198 characters of definitions) |

## Summary

| model | quant_file | mode | n | success_% | expected_tools_in_order_% | last_tool_ok_% | no_tool_correct_% | answer_check_% | answered_% | mean_tool_calls | failed_calls | context_full | repeated_call | max_prompt_tokens | mean_s_per_question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-1.5b-instruct | qwen2.5-1.5b-instruct-q4_k_m.gguf | native | 6 | 0.0 | 0.0 | 33.3 |  |  | 100.0 | 1 | 0 | 0 | 0 | 5954 | 49.1 |
| qwen2.5-1.5b-instruct | qwen2.5-1.5b-instruct-q4_k_m.gguf | router | 6 | 16.7 | 16.7 | 100.0 |  |  | 100.0 | 1.33 | 0 | 0 | 3 | 2066 | 36.8 |

## Questions

| model | mode | id | question | expected_tools | tools_called | success | answer_ok | stop_reason | total_s | final_answer |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-1.5b-instruct | native | M01 | Which statistical datasets does MoSPI provide? Name a few. | list_datasets | (none) | False |  | answer | 116.34 | MoSPI provides a wide range of statistical datasets covering various aspects of the economy, employment, prices, industry, national accounts, health, education, disability, housing, environment, and more. Here are a few examples:  1. **PLFS (Labour Force Survey)**: This dataset covers employment, wages, and unemployment rates. It provides detailed information on the labor force, employment, and unemployment rates across different states and years.  2. **CPI (Consumer Price Index)**: This dataset tracks the prices of goods and services consumed by households. It helps in understanding inflation |
| qwen2.5-1.5b-instruct | native | M02 | What is the latest all-India unemployment rate according to PLFS? | get_indicators > get_metadata > get_data | list_datasets | False |  | answer | 34.4 | The latest all-India unemployment rate according to PLFS is 4.5%. |
| qwen2.5-1.5b-instruct | native | M03 | What is the female labour force participation rate in India according to PLFS? | get_indicators > get_metadata > get_data | get_data | False |  | answer | 15.85 | The female labour force participation rate in India according to PLFS is not available for the specified indicator code and frequency code. Please check the indicator code and frequency code and try again. |
| qwen2.5-1.5b-instruct | native | M04 | What was India's real GDP growth rate in the latest year in the National Accounts Statistics (NAS)? | get_indicators > get_metadata > get_data | list_datasets > get_indicators | False |  | answer | 72.08 | The latest year for the National Accounts Statistics (NAS) dataset is 2011-12. To find India's real GDP growth rate in the latest year, you would need to specify the base year as 2011-12 in the filters when calling the `get_data` function. |
| qwen2.5-1.5b-instruct | native | M05 | What is the latest all-India Consumer Price Index (CPI) general index? | get_metadata > get_data | list_datasets | False |  | answer | 43.28 | The latest all-India Consumer Price Index (CPI) general index is the All-India state code 37, which is used for state-level analysis at the group level. The food-inflation (CFPI) group differs by base year. To get the specific base year and CFPI group, you would need to call the `get_metadata` function with the appropriate base year and CFPI group. |
| qwen2.5-1.5b-instruct | native | M06 | What is the latest all-India Index of Industrial Production (IIP) general index? | get_metadata > get_data | get_data | False |  | answer | 12.79 | The latest all-India Index of Industrial Production (IIP) general index is not available for the latest year as it is not provided in the dataset. You can check the base year for the latest year or use the available base years provided in the dataset. |
| qwen2.5-1.5b-instruct | router | M01 | Which statistical datasets does MoSPI provide? Name a few. | list_datasets | list_datasets > get_data | True |  | repeated_call | 72.53 | MoSPI provides several statistical datasets, including:  1. Periodic Labour Force Survey (PLFS) 2. Consumer Price Index (CPI) 3. Index of Industrial Production (IIP) 4. Index of Service Production (ISP) 5. Annual Survey of Industries (ASI) 6. National Accounts Statistics (NAS)  These datasets cover various aspects of economic and labor market indicators, including labor force participation, inflation, industrial production, service production, factory-level financials, and national accounts statistics. |
| qwen2.5-1.5b-instruct | router | M02 | What is the latest all-India unemployment rate according to PLFS? | get_indicators > get_metadata > get_data | get_data | False |  | answer | 19.73 | The reference facts do not provide the latest all-India unemployment rate according to PLFS. |
| qwen2.5-1.5b-instruct | router | M03 | What is the female labour force participation rate in India according to PLFS? | get_indicators > get_metadata > get_data | get_data | False |  | repeated_call | 60.83 | According to the PLFS data, the female labour force participation rate in India is 65.5% for the year 2025. |
| qwen2.5-1.5b-instruct | router | M04 | What was India's real GDP growth rate in the latest year in the National Accounts Statistics (NAS)? | get_indicators > get_metadata > get_data | get_data > get_data | False |  | repeated_call | 26.31 | The reference facts indicate that the requested data is not available because the parameters are missing. Therefore, I cannot provide the answer to the user's question based on the given information. |
| qwen2.5-1.5b-instruct | router | M05 | What is the latest all-India Consumer Price Index (CPI) general index? | get_metadata > get_data | get_data | False |  | answer | 20.07 | The reference facts do not provide the latest all-India Consumer Price Index (CPI) general index. |
| qwen2.5-1.5b-instruct | router | M06 | What is the latest all-India Index of Industrial Production (IIP) general index? | get_metadata > get_data | get_data | False |  | answer | 21.21 | The reference facts do not provide the latest all-India Index of Industrial Production (IIP) general index. To answer this question, I would need to look up the most recent data for this specific index. |
