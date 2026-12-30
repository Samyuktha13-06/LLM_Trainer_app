# MCP experiment 20261230_140841_fetch

## Setup

| item | value |
|---|---|
| timestamp | 2026-12-30T14:08:43 |
| os | Windows-11-10.0.26300-SP0 |
| cpu | Intel64 Family 6 Model 140 Stepping 1, GenuineIntel |
| cpu_count | 4 |
| python | 3.13.7 |
| ram_gb | 15.7 |
| llama-cpp-python | 0.3.38 |
| fastmcp | 4.2.9 |
| mcp | 2.4.1 |
| server | fetch |
| n_ctx | 16384 |
| threads | 2 |
| temperature | 0.0 |
| seed | 42 |
| max_tokens | 512 |
| max_steps | 6 |
| max_result_chars | 4000 |
| max_desc_chars | None |
| no_think | True |
| tools | 1 (1410 characters of definitions) |

## Summary

| model | quant_file | mode | n | success_% | expected_tools_in_order_% | last_tool_ok_% | no_tool_correct_% | answer_check_% | answered_% | mean_tool_calls | failed_calls | context_full | repeated_call | max_prompt_tokens | mean_s_per_question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | Qwen3-1.7B-Q4_K_M.gguf | native | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.67 | 0 | 0 | 0 | 644 | 11.8 |
| Qwen3-1.7B | Qwen3-1.7B-Q4_K_M.gguf | router | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.67 | 0 | 0 | 1 | 275 | 12.9 |

## Questions

| model | mode | id | question | expected_tools | tools_called | success | answer_ok | stop_reason | total_s | final_answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | native | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | answer | 18.93 | The main heading of the page is "Example Domain". |
| Qwen3-1.7B | native | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | answer | 13.79 | The website https://www.mospi.gov.in/ is the official website of the Ministry of State for Personnel, Public Grievances, and Chauri-Chaura. It provides information and services related to the administration of the government, including details about public grievances, personnel matters, and other related issues. |
| Qwen3-1.7B | native | F03 | What does the HTTP status code 404 mean? | (none) | (none) | True |  | answer | 2.53 | The HTTP status code 404 means "Not Found." It indicates that the server could not find the requested resource. |
| Qwen3-1.7B | router | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | repeated_call | 16.4 | The main heading of the page at https://example.com is "Example Domain". |
| Qwen3-1.7B | router | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | answer | 15.37 | The website https://www.mospi.gov.in is the official website of the Ministry of Home Affairs in India. It provides information and services related to Indian immigration, citizenship, and other home affairs matters. |
| Qwen3-1.7B | router | F03 | What does the HTTP status code 404 mean? | (none) | (none) | True |  | answer | 7.07 | The HTTP status code 404 means "Not Found." It indicates that the server could not find the requested resource on the server. |
