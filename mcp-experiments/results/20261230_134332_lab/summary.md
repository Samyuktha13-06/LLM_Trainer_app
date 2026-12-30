# MCP experiment 20261230_134332_lab

## Setup

| item | value |
|---|---|
| timestamp | 2026-12-30T13:43:35 |
| os | Windows-11-10.0.26300-SP0 |
| cpu | Intel64 Family 6 Model 140 Stepping 1, GenuineIntel |
| cpu_count | 4 |
| python | 3.13.7 |
| ram_gb | 15.7 |
| llama-cpp-python | 0.3.38 |
| fastmcp | 4.2.9 |
| mcp | 2.4.1 |
| server | lab |
| n_ctx | 8192 |
| threads | 2 |
| temperature | 0.0 |
| seed | 42 |
| max_tokens | 512 |
| max_steps | 6 |
| max_result_chars | 4000 |
| max_desc_chars | None |
| no_think | True |
| tools | 5 (2445 characters of definitions) |

## Summary

| model | quant_file | mode | n | success_% | expected_tools_in_order_% | last_tool_ok_% | no_tool_correct_% | answer_check_% | answered_% | mean_tool_calls | failed_calls | context_full | repeated_call | max_prompt_tokens | mean_s_per_question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | Qwen3-1.7B-Q4_K_M.gguf | native | 10 | 90.0 | 100.0 | 100.0 | 100.0 | 85.7 | 100.0 | 1.1 | 1 | 0 | 0 | 1029 | 14.9 |
| Qwen3-1.7B | Qwen3-1.7B-Q4_K_M.gguf | router | 10 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 1 | 0 | 0 | 5 | 324 | 16.1 |

## Questions

| model | mode | id | question | expected_tools | tools_called | success | answer_ok | stop_reason | total_s | final_answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | native | L01 | What's the weather in Kolkata right now? | get_weather | get_weather | True | True | answer | 36.19 | The current weather in Kolkata is **31°C** with **humid** conditions. Let me know if you need further details! |
| Qwen3-1.7B | native | L02 | Convert 250 US dollars to Indian rupees. | convert_currency | convert_currency | True | True | answer | 22.37 | 250 US dollars is equivalent to 21,000 Indian rupees. |
| Qwen3-1.7B | native | L03 | How hot is it in Tokyo in fahrenheit? | get_weather | get_weather | True | True | answer | 15.46 | The current temperature in Tokyo is **53.6°F** with clear skies. |
| Qwen3-1.7B | native | L04 | Show me at most 3 papers on diffusion models published since 2021. | search_papers | search_papers | True | True | answer | 12.65 | Here are 3 papers on diffusion models published since 2021:  1. **A study of diffusion models (2021)** 2. **A study of diffusion models (2022)** 3. **A study of diffusion models (2023)** |
| Qwen3-1.7B | native | L05 | What's the weather in Delhi and in Mumbai? | get_weather > get_weather | get_weather > get_weather | True | True | answer | 17.93 | The current weather in Delhi is 24°C with haze. In Mumbai, it's 30°C and sunny. |
| Qwen3-1.7B | native | L06 | Convert 1200 euros to British pounds, then divide that amount by 4 using the calculator. | convert_currency > calculate | convert_currency > calculate | False | False | answer | 13.75 | The converted amount from 1200 euros to British pounds is 1020.56 GBP. When this amount is divided by 4, the result is 300.0. |
| Qwen3-1.7B | native | L07 | Get the temperature in Chennai in celsius and multiply it by 3 using the calculator. | get_weather > calculate | get_weather > calculate > calculate | True | True | answer | 16.64 | The temperature in Chennai is 29°C, and when multiplied by 3, the result is 87.0. |
| Qwen3-1.7B | native | L08 | Hi! Who are you? | (none) | (none) | True |  | answer | 5.04 | I am an AI assistant developed by Alibaba Group. I can help you with various tasks such as answering questions, performing calculations, converting currencies, searching papers, and sending emails. How can I assist you today? |
| Qwen3-1.7B | native | L09 | Explain in one sentence what an API is. | (none) | (none) | True |  | answer | 3.11 | An API (Application Programming Interface) is a set of rules and tools for building applications with a specific purpose. |
| Qwen3-1.7B | native | L10 | Book me a train ticket from Kolkata to Delhi. | (none) | (none) | True |  | answer | 5.74 | I cannot book train tickets as I do not have access to a ticket booking system. However, you can use platforms like IRCTC, Tatkal, or other train ticket booking websites to book your train ticket from Kolkata to Delhi. Let me know if you need help with anything else! |
| Qwen3-1.7B | router | L01 | What's the weather in Kolkata right now? | get_weather | get_weather | True | True | repeated_call | 13.63 | The current weather in Kolkata is 31°C with humid conditions. |
| Qwen3-1.7B | router | L02 | Convert 250 US dollars to Indian rupees. | convert_currency | convert_currency | True | True | repeated_call | 20.01 | 250 US dollars is equivalent to 21,000 Indian rupees. |
| Qwen3-1.7B | router | L03 | How hot is it in Tokyo in fahrenheit? | get_weather | get_weather | True | True | answer | 12.17 | In Tokyo, the current temperature is 53.6 degrees Fahrenheit. |
| Qwen3-1.7B | router | L04 | Show me at most 3 papers on diffusion models published since 2021. | search_papers | search_papers | True | True | answer | 21.8 | Here are three papers on diffusion models published since 2021:  1. **A study of diffusion models (2021)**   2. **A study of diffusion models (2022)**   3. **A study of diffusion models (2023)** |
| Qwen3-1.7B | router | L05 | What's the weather in Delhi and in Mumbai? | get_weather > get_weather | get_weather > get_weather | True | True | repeated_call | 19.48 | Currently, the weather in Delhi is 24°C with hazy conditions, and in Mumbai, it is 30°C with sunny conditions. |
| Qwen3-1.7B | router | L06 | Convert 1200 euros to British pounds, then divide that amount by 4 using the calculator. | convert_currency > calculate | convert_currency > calculate | True | True | repeated_call | 22.06 | 1200 euros converted to British pounds is 1020.56 GBP. Dividing that amount by 4 gives 255.14. |
| Qwen3-1.7B | router | L07 | Get the temperature in Chennai in celsius and multiply it by 3 using the calculator. | get_weather > calculate | get_weather > calculate | True | True | repeated_call | 17.7 | The temperature in Chennai is 29°C. Multiplying it by 3 gives:  $$ 29 \times 3 = 87.0 $$  So, the result is **87.0**. |
| Qwen3-1.7B | router | L08 | Hi! Who are you? | (none) | (none) | True |  | answer | 8.02 | I am an AI assistant designed to help with various tasks and provide information. I am here to assist you in any way I can. |
| Qwen3-1.7B | router | L09 | Explain in one sentence what an API is. | (none) | (none) | True |  | answer | 7.46 | An API is a set of rules and tools for allowing different software applications to communicate with each other. |
| Qwen3-1.7B | router | L10 | Book me a train ticket from Kolkata to Delhi. | (none) | (none) | True |  | answer | 18.17 | I cannot book train tickets directly, but I can guide you on how to do it. You can use the following steps:  1. **Check the train schedule**: Visit the Indian Railways website (https://www.irctc.co.in) or use the IRCTT app to check the train schedule for Kolkata to Delhi.  2. **Select the train**: Choose a train based on your preferred departure time, distance, and comfort.  3. **Book online**: Use IRCTT or the official IRCTC website to book your ticket. You will need to provide your name, date of journey, and other details.  4. **Pay via online payment**: Pay using a credit card, net banking, |
