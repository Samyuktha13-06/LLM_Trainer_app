# MCP experiment 20261230_140023_fetch

## Setup

| item | value |
|---|---|
| timestamp | 2026-12-30T14:00:27 |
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
| no_think | False |
| tools | 1 (1410 characters of definitions) |

## Summary

| model | quant_file | mode | n | success_% | expected_tools_in_order_% | last_tool_ok_% | no_tool_correct_% | answer_check_% | answered_% | mean_tool_calls | failed_calls | context_full | repeated_call | max_prompt_tokens | mean_s_per_question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-1.5b-instruct | qwen2.5-1.5b-instruct-q4_k_m.gguf | native | 3 | 66.7 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 1 | 0 | 0 | 0 | 1657 | 26.8 |
| qwen2.5-1.5b-instruct | qwen2.5-1.5b-instruct-q4_k_m.gguf | router | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.67 | 0 | 0 | 2 | 261 | 11.7 |
| Llama 3.2 3B Instruct | Llama-3.2-3B-Instruct-Q4_K_M.gguf | native | 3 | 66.7 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 2.67 | 6 | 0 | 2 | 1024 | 59.0 |
| Llama 3.2 3B Instruct | Llama-3.2-3B-Instruct-Q4_K_M.gguf | router | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.67 | 0 | 0 | 0 | 279 | 22.5 |
| xLAM 2 1b Fc R | xLAM-2-1B-fc-r-Q4_K_M.gguf | native | 3 | 66.7 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 1.67 | 3 | 0 | 2 | 681 | 14.8 |
| xLAM 2 1b Fc R | xLAM-2-1B-fc-r-Q4_K_M.gguf | router | 3 | 66.7 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 1 | 0 | 0 | 0 | 1209 | 24.3 |

## Questions

| model | mode | id | question | expected_tools | tools_called | success | answer_ok | stop_reason | total_s | final_answer |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-1.5b-instruct | native | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | answer | 32.88 | The main heading of the page is "# Example Domain". |
| qwen2.5-1.5b-instruct | native | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | answer | 12.56 | The website https://www.mospi.gov.in/ is not accessible due to a technical issue. |
| qwen2.5-1.5b-instruct | native | F03 | What does the HTTP status code 404 mean? | (none) | fetch | False |  | answer | 35.03 | HTTP status code 404 means that the requested resource could not be found. This is often referred to as a "not found" error. When a 404 error occurs, it indicates that the server is unable to find the requested resource. This could be due to the resource not existing, or the resource being moved or deleted. It is important to handle 404 errors gracefully in your application to provide a good user experience. |
| qwen2.5-1.5b-instruct | router | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | repeated_call | 14.07 | The main heading of the page is "# Example Domain". |
| qwen2.5-1.5b-instruct | router | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | repeated_call | 15.1 | The website is not accessible due to a technical issue. |
| qwen2.5-1.5b-instruct | router | F03 | What does the HTTP status code 404 mean? | (none) | (none) | True |  | answer | 5.98 | The HTTP status code 404 means that the requested resource could not be found. |
| Llama 3.2 3B Instruct | native | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | repeated_call | 42.82 | The main heading of the page is "# Example Domain". |
| Llama 3.2 3B Instruct | native | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | repeated_call | 51.05 | Unfortunately, I was unable to simplify the content of the website https://www.mospi.gov.in/ due to an error. However, I can tell you that MOSPI stands for Ministry of Statistics and Programme Implementation, which is a government ministry in India. |
| Llama 3.2 3B Instruct | native | F03 | What does the HTTP status code 404 mean? | (none) | fetch > fetch > fetch > fetch > fetch > fetch | False |  | max_steps | 83.23 | The HTTP status code 404 means "Not Found". It is a common status code used to indicate that the requested resource could not be found on the server. This can happen for a variety of reasons, such as a typo in the URL, a deleted or moved resource, or a misconfigured server. When a 404 error occurs, the server typically returns this status code in the HTTP response header, along with a message indicating that the requested resource was not found. |
| Llama 3.2 3B Instruct | router | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | answer | 21.34 | The main heading of the page is "# Example Domain". |
| Llama 3.2 3B Instruct | router | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | answer | 31.91 | Unfortunately, I was unable to fetch the contents of the website https://www.mospi.gov.in/ due to an error. However, based on my general knowledge, I can tell you that MOSPI stands for Ministry of State (Irrigation and Water Management), and it is a government ministry in India. |
| Llama 3.2 3B Instruct | router | F03 | What does the HTTP status code 404 mean? | (none) | (none) | True |  | answer | 14.27 | The HTTP status code 404 means "Not Found". It is an indication that the requested resource could not be found on the server. |
| xLAM 2 1b Fc R | native | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | answer | 12.28 | The main heading of the page is "Example Domain". |
| xLAM 2 1b Fc R | native | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch > extract_text > get_page_source | True |  | repeated_call | 16.83 | [{"name": "fetch", "arguments": {"url": "https://www.mospi.gov.in/"}}] |
| xLAM 2 1b Fc R | native | F03 | What does the HTTP status code 404 mean? | (none) | fetch | False |  | repeated_call | 15.17 | [{"name": "get_status_code", "arguments": {"url": "https://www.w3schools.com/http/status_codes.asp"}}] |
| xLAM 2 1b Fc R | router | F01 | Fetch https://example.com and tell me the main heading of the page. | fetch | fetch | True | True | answer | 13.01 | The main heading of the page is "Example Domain". |
| xLAM 2 1b Fc R | router | F02 | Read https://www.mospi.gov.in/ and summarise what the website is about in two sentences. | fetch | fetch | True |  | answer | 12.88 | The website "https://www.mospi.gov.in/" is not accessible due to a page failure. |
| xLAM 2 1b Fc R | router | F03 | What does the HTTP status code 404 mean? | (none) | fetch | False |  | answer | 47.1 | The HTTP status code 404 means that the requested resource could not be found. |
