# MCP experiment 20261230_134852_time

## Setup

| item | value |
|---|---|
| timestamp | 2026-12-30T13:48:53 |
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
| no_think | False |
| tools | 3 (2394 characters of definitions) |

## Summary

| model | quant_file | mode | n | success_% | expected_tools_in_order_% | last_tool_ok_% | no_tool_correct_% | answer_check_% | answered_% | mean_tool_calls | failed_calls | context_full | repeated_call | max_prompt_tokens | mean_s_per_question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-1.5b-instruct | qwen2.5-1.5b-instruct-q4_k_m.gguf | native | 5 | 100.0 | 100.0 | 100.0 | 100.0 |  | 100.0 | 0.8 | 0 | 0 | 0 | 1047 | 10.4 |
| qwen2.5-1.5b-instruct | qwen2.5-1.5b-instruct-q4_k_m.gguf | router | 5 | 60.0 | 50.0 | 50.0 | 100.0 |  | 100.0 | 0.6 | 1 | 0 | 3 | 345 | 15.3 |
| Llama 3.2 3B Instruct | Llama-3.2-3B-Instruct-Q4_K_M.gguf | native | 5 | 80.0 | 100.0 | 100.0 | 0.0 |  | 100.0 | 1.2 | 0 | 0 | 2 | 1155 | 29.6 |
| Llama 3.2 3B Instruct | Llama-3.2-3B-Instruct-Q4_K_M.gguf | router | 5 | 100.0 | 100.0 | 100.0 | 100.0 |  | 100.0 | 1.2 | 2 | 0 | 2 | 347 | 28.2 |
| xLAM 2 1b Fc R | xLAM-2-1B-fc-r-Q4_K_M.gguf | native | 5 | 100.0 | 100.0 | 100.0 | 100.0 |  | 100.0 | 1 | 0 | 0 | 0 | 1123 | 7.9 |
| xLAM 2 1b Fc R | xLAM-2-1B-fc-r-Q4_K_M.gguf | router | 5 | 80.0 | 100.0 | 75.0 | 100.0 |  | 100.0 | 0.8 | 1 | 0 | 3 | 345 | 13.2 |

## Questions

| model | mode | id | question | expected_tools | tools_called | success | answer_ok | stop_reason | total_s | final_answer |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-1.5b-instruct | native | T01 | What time is it now in Tokyo? | get_current_time | get_current_time | True |  | answer | 18.57 | The current time in Tokyo is 17:19:09 on December 30, 2026. It is not a Daylight Saving Time (DST) day. |
| qwen2.5-1.5b-instruct | native | T02 | What day of the week is it in London today? | get_current_time | get_current_time | True |  | answer | 7.36 | The day of the week in London today is Wednesday. |
| qwen2.5-1.5b-instruct | native | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | answer | 10.7 | The time in New York is 23:00 on December 29, 2026, which is 10.5 hours after 09:30 in Kolkata. |
| qwen2.5-1.5b-instruct | native | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | answer | 11.72 | The time 18:00 in London (Europe/London) is 03:00 in Asia/Tokyo (Asia/Tokyo). The time difference is +9.0 hours. There is no later occurrence of this time in the target timezone. |
| qwen2.5-1.5b-instruct | native | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 3.61 | A time zone is an area of the Earth that shares the same standard time, typically defined by the World Organization of the Watchmakers of the Americas (WOMA). |
| qwen2.5-1.5b-instruct | router | T01 | What time is it now in Tokyo? | get_current_time | get_time_ago | False |  | repeated_call | 22.87 | The reference facts do not provide the current time in Tokyo. To answer the user's question, I would need to use a tool that can determine the current time based on the specified timezone. |
| qwen2.5-1.5b-instruct | router | T02 | What day of the week is it in London today? | get_current_time | (none) | False |  | answer | 6.08 | Today is Thursday. |
| qwen2.5-1.5b-instruct | router | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | repeated_call | 20.34 | If it is 09:30 in Kolkata, it is 23:00 (11 PM) in New York. |
| qwen2.5-1.5b-instruct | router | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | repeated_call | 19.5 | The time 18:00 London time is 03:00 in Asia/Tokyo time. |
| qwen2.5-1.5b-instruct | router | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 7.54 | A time zone is an area of the Earth that shares the same standard time. |
| Llama 3.2 3B Instruct | native | T01 | What time is it now in Tokyo? | get_current_time | get_current_time > convert_time | True |  | answer | 51.81 | Note: The 'time_difference' key is not present in the original function definition. It was added by the convert_time function to provide additional information about the time difference between the two timezones. |
| Llama 3.2 3B Instruct | native | T02 | What day of the week is it in London today? | get_current_time | get_current_time | True |  | repeated_call | 14.35 | Today in London is Wednesday. |
| Llama 3.2 3B Instruct | native | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | answer | 48.05 | This result shows the time 09:30 in Kolkata (Asia/Kolkata) converted to New York (America/New_York). The result is 23:00 (9:30 PM) on December 29, 2026, in New York, which is 10.5 hours behind Kolkata. |
| Llama 3.2 3B Instruct | native | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | answer | 16.0 | This result shows the time difference between London and Tokyo, as well as the later occurrence of the time in Tokyo. |
| Llama 3.2 3B Instruct | native | T05 | What is a time zone? Answer in one sentence. | (none) | get_current_time | False |  | repeated_call | 17.64 | A time zone is a region on Earth that follows a uniform standard time, usually based on the mean solar time at a specific meridian, and is often identified by its offset from Coordinated Universal Time (UTC). |
| Llama 3.2 3B Instruct | router | T01 | What time is it now in Tokyo? | get_current_time | get_current_time > convert_time | True |  | answer | 33.4 | Based on the reference facts, the current time in Tokyo is 17:23:48 (5:23:48 PM) on December 30, 2026, in the Asia/Tokyo timezone. |
| Llama 3.2 3B Instruct | router | T02 | What day of the week is it in London today? | get_current_time | get_current_time > convert_time | True |  | answer | 29.52 | Based on the reference facts, today's day of the week in London is Wednesday. |
| Llama 3.2 3B Instruct | router | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | repeated_call | 35.3 | According to the reference facts, the time difference between Kolkata and New York is -10.5 hours.   So, if it's 09:30 in Kolkata, we need to subtract 10.5 hours from this time.  09:30 - 10.5 hours = 22:30 (or 10:30 PM) in New York. |
| Llama 3.2 3B Instruct | router | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | repeated_call | 29.1 | The time 18:00 London time is equivalent to 03:00 Asia/Tokyo time. |
| Llama 3.2 3B Instruct | router | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 13.69 | A time zone is a region on Earth that follows a uniform standard time, usually determined by its offset from Coordinated Universal Time (UTC), which is the primary time standard by which the world regulates clocks and time. |
| xLAM 2 1b Fc R | native | T01 | What time is it now in Tokyo? | get_current_time | get_current_time | True |  | answer | 16.12 | The current time in Tokyo is 17:26 (5:26 PM) on December 30, 2026. |
| xLAM 2 1b Fc R | native | T02 | What day of the week is it in London today? | get_current_time | get_current_time | True |  | answer | 2.97 | Today is Wednesday in London. |
| xLAM 2 1b Fc R | native | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | get_current_time > convert_time | True |  | answer | 10.25 | In New York, it would be 23:00 (11 PM) on December 29, which is 10 hours and 30 minutes after 09:30 in Kolkata. |
| xLAM 2 1b Fc R | native | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | answer | 7.77 | The converted time from London to Tokyo is 03:00 on December 31st, 2026. The time difference is +9 hours, and there is no later occurrence needed. |
| xLAM 2 1b Fc R | native | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 2.32 | A time zone is an area of the world that uses the same standard time for civil purposes, typically based on the local solar time at a specified meridian. |
| xLAM 2 1b Fc R | router | T01 | What time is it now in Tokyo? | get_current_time | get_current_time | False |  | answer | 9.15 | The reference facts indicate that the tool 'get_current_time' does not support the timezone 'Tokyo', as it is not a valid IANA timezone name. |
| xLAM 2 1b Fc R | router | T02 | What day of the week is it in London today? | get_current_time | get_current_time | True |  | repeated_call | 9.29 | The current day of the week in London is Wednesday. |
| xLAM 2 1b Fc R | router | T03 | If it is 09:30 in Kolkata, what time is it in New York? | convert_time | convert_time | True |  | repeated_call | 18.6 | The time in New York is 23:00 (11 PM) on December 29, 2026. |
| xLAM 2 1b Fc R | router | T04 | Convert 18:00 London time to Asia/Tokyo time. | convert_time | convert_time | True |  | repeated_call | 22.02 | The conversion of 18:00 London time to Asia/Tokyo time results in 03:00 in the morning on December 31st, 2026 in Tokyo. The time difference between the two locations is +9 hours, and since it is later in the day in London, the time in Tokyo is earlier. |
| xLAM 2 1b Fc R | router | T05 | What is a time zone? Answer in one sentence. | (none) | (none) | True |  | answer | 7.02 | A time zone is an area of the world that uses the same standard time for civil purposes, typically based on the local solar time of the capital city of the zone. |
