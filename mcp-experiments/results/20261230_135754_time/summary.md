# MCP experiment 20261230_135754_time

## Setup

| item | value |
|---|---|
| timestamp | 2026-12-30T13:57:56 |
| os | Windows-11-10.0.26300-SP0 |
| cpu | Intel64 Family 6 Model 140 Stepping 1, GenuineIntel |
| cpu_count | 4 |
| python | 3.13.7 |
| ram_gb | 15.7 |
| llama-cpp-python | 0.3.38 |
| fastmcp | 4.2.9 |
| mcp | 2.4.1 |
| server | time |
| n_ctx | 8192 |
| threads | 2 |
| temperature | 0.0 |
| seed | 42 |
| max_tokens | 512 |
| max_steps | 6 |
| max_result_chars | 4000 |
| max_desc_chars | None |
| no_think | True |
| tools | 3 (2394 characters of definitions) |

## Summary

| model | quant_file | mode | n | success_% | expected_tools_in_order_% | last_tool_ok_% | no_tool_correct_% | answer_check_% | answered_% | mean_tool_calls | failed_calls | context_full | repeated_call | max_prompt_tokens | mean_s_per_question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | Qwen3-1.7B-Q4_K_M.gguf | native | 5 | 80.0 | 75.0 | 75.0 | 100.0 |  | 100.0 | 0.6 | 0 | 0 | 0 | 1033 | 11.1 |
| Qwen3-1.7B | Qwen3-1.7B-Q4_K_M.gguf | router | 5 | 100.0 | 100.0 | 100.0 | 100.0 |  | 100.0 | 1 | 1 | 0 | 2 | 350 | 17.0 |

## Questions

| model | mode | id | question | expected_tools | tools_called | success | answer_ok | stop_reason | total_s | final_answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | native | T01 | What time is it now in Tokyo? | get_current_time | get_current_time | True |  | answer | 22.08 | Now, it is 17:28:15 in Tokyo. The current day is Wednesday, and there is no daylight saving time in effect. |
| Qwen3-1.7B | native | T02 | What day of the week is it in London today? | get_current_time | (none) | False |  | answer | 1.41 | The current day in London is Wednesday. |
| Qwen3-1.7B | native | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | answer | 12.87 | The current time in New York is 10 hours and 30 minutes behind Kolkata. So, if it is 09:30 in Kolkata, it is 23:00 in New York. |
| Qwen3-1.7B | native | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | answer | 14.87 | The time conversion from London (Europe/London) to Tokyo (Asia/Tokyo) for 18:00 on December 30, 2026, resulted in 03:00 on December 31, 2026. The time difference is +9 hours. |
| Qwen3-1.7B | native | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 4.52 | A time zone is a specific region on Earth that shares the same standard time due to its position relative to the Prime Meridian and the Earth's rotation. |
| Qwen3-1.7B | router | T01 | What time is it now in Tokyo? | get_current_time | get_current_time > convert_time | True |  | repeated_call | 29.61 | The current time in Tokyo is 17:29 on December 30, 2026. |
| Qwen3-1.7B | router | T02 | What day of the week is it in London today? | get_current_time | get_current_time | True |  | repeated_call | 11.76 | Today, December 30, 2026, in London is a Wednesday. |
| Qwen3-1.7B | router | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | answer | 16.05 | If it is 09:30 in Kolkata, then it is 23:00 in New York. |
| Qwen3-1.7B | router | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | answer | 19.96 | The conversion of 18:00 London time to Asia/Tokyo time is as follows:  - **18:00 London time** (Europe/London) corresponds to **03:00 Asia/Tokyo** (the time difference is +9 hours). - Therefore, **18:00 London time** is **03:00 Asia/Tokyo**. |
| Qwen3-1.7B | router | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 7.57 | A time zone is a region on Earth that shares the same standard time due to its position relative to the Prime Meridian and the Earth's rotation. |
