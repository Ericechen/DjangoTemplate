document.addEventListener('DOMContentLoaded', () => {
    const inputs = document.querySelectorAll('.code-input');
    const resendBtn = document.getElementById('resend-btn');
    const countdownSpan = document.getElementById('countdown');

    if (inputs.length > 0) {
        // 預設聚焦於第一個框
        inputs[0].focus();

        inputs.forEach((input, index) => {
            // 監聽輸入
            input.addEventListener('input', (e) => {
                // 只允許輸入數字
                input.value = input.value.replace(/[^0-9]/g, '');
                if (input.value && index < inputs.length - 1) {
                    inputs[index + 1].focus();
                }
            });

            // 監聽鍵盤
            input.addEventListener('keydown', (e) => {
                if (e.key === 'Backspace' && !input.value && index > 0) {
                    inputs[index - 1].focus();
                }
            });

            // 支援貼上功能
            input.addEventListener('paste', (e) => {
                e.preventDefault();
                const text = e.clipboardData.getData('text').trim();
                if (/^\d{6}$/.test(text)) {
                    inputs.forEach((inp, idx) => {
                        inp.value = text[idx];
                    });
                    inputs[5].focus();
                }
            });
        });
    }

    if (resendBtn && countdownSpan) {
        // 60秒重新發送倒數計時器
        let timeLeft = 60;

        const timer = setInterval(() => {
            timeLeft--;
            if (timeLeft <= 0) {
                clearInterval(timer);
                resendBtn.disabled = false;
                resendBtn.classList.remove('opacity-50', 'cursor-not-allowed');
                resendBtn.classList.add('text-[#0066cc]', 'hover:underline');
                countdownSpan.textContent = '';
            } else {
                countdownSpan.textContent = ` (${timeLeft}秒)`;
            }
        }, 1000);

        resendBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (timeLeft <= 0) {
                document.getElementById('resend-form').submit();
            }
        });
    }
});
