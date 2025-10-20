# إعداد Ollama للوصول من أجهزة أخرى

## 🖥️ على الكمبيوتر القوي (Server)

### Windows:

1. **أوقف Ollama إذا كان يعمل:**
   ```powershell
   taskkill /F /IM ollama.exe
   ```

2. **شغّل Ollama للاستماع على جميع الواجهات:**
   ```powershell
   # في PowerShell
   $env:OLLAMA_HOST="0.0.0.0:11434"
   ollama serve
   ```

3. **أو أضف متغير بيئة دائم:**
   - افتح **System Properties** → **Environment Variables**
   - أضف متغير جديد:
     - الاسم: `OLLAMA_HOST`
     - القيمة: `0.0.0.0:11434`
   - أعد تشغيل Ollama

### Linux/Mac:

```bash
# تعيين المتغير وتشغيل Ollama
export OLLAMA_HOST=0.0.0.0:11434
ollama serve
```

أو أضفه إلى `~/.bashrc` أو `~/.zshrc`:
```bash
echo 'export OLLAMA_HOST=0.0.0.0:11434' >> ~/.bashrc
source ~/.bashrc
```

---

## 🔥 السماح بالاتصال عبر Firewall

### Windows Firewall:

```powershell
# السماح بالمنفذ 11434
New-NetFirewallRule -DisplayName "Ollama Server" -Direction Inbound -LocalPort 11434 -Protocol TCP -Action Allow
```

### Linux (UFW):

```bash
sudo ufw allow 11434/tcp
```

---

## 📱 على الكمبيوتر العميل (Smart Mijharr)

### الطريقة 1: عبر واجهة البرنامج

1. افتح صفحة **النماذج**
2. اضغط **+ إضافة نموذج جديد**
3. املأ البيانات:
   ```
   الاسم المعروض: Llama 3.1 70B (Remote)
   النوع: Ollama
   اسم النموذج: llama3.1:70b
   Base URL: http://192.168.1.100:11434
   ```
   (غيّر `192.168.1.100` إلى IP الكمبيوتر القوي)
4. احفظ

### الطريقة 2: تعديل env.generated

```env
OLLAMA_BASE_URL=http://192.168.1.100:11434
OLLAMA_MODEL=llama3.1:70b
```

---

## 🧪 اختبار الاتصال

### من المتصفح:
افتح: `http://192.168.1.100:11434/api/tags`

يجب أن ترى قائمة بالنماذج المتاحة.

### من Smart Mijharr:
استخدم زر **"Test Model"** في صفحة النماذج.

---

## 🚀 نماذج Ollama الموصى بها للكمبيوتر القوي

| النموذج | الحجم | RAM المطلوب | للعربية | الاستخدام |
|---------|-------|-------------|---------|-----------|
| `llama3.1:70b` | 40 GB | 64 GB | ⭐⭐⭐⭐ | الأفضل عموماً |
| `qwen2.5:72b` | 41 GB | 64 GB | ⭐⭐⭐⭐⭐ | ممتاز للعربية |
| `mixtral:8x7b` | 26 GB | 32 GB | ⭐⭐⭐⭐ | سريع وقوي |
| `deepseek-r1:70b` | 40 GB | 64 GB | ⭐⭐⭐⭐⭐ | ممتاز للعربية |
| `llama3.1:8b` | 4.7 GB | 8 GB | ⭐⭐⭐ | للأجهزة المتوسطة |

---

## ⚡ تحسين الأداء

### على الكمبيوتر القوي:

1. **استخدم GPU:**
   ```bash
   # Ollama يستخدم GPU تلقائياً إذا كان متاحاً
   ollama run llama3.1:70b
   ```

2. **زيادة عدد GPU Layers:**
   ```bash
   export OLLAMA_NUM_GPU=99  # استخدام GPU بالكامل
   ```

3. **تشغيل عدة نماذج:**
   ```bash
   # Ollama يدير الذاكرة تلقائياً
   ollama run llama3.1:70b &
   ollama run qwen2.5:72b
   ```

---

## 🔒 الأمان (اختياري)

إذا كان الكمبيوتر القوي في شبكة عامة، استخدم:

### SSH Tunnel:
```bash
# على الكمبيوتر العميل
ssh -L 11434:localhost:11434 user@remote-server
```

ثم استخدم: `http://localhost:11434`

### Nginx Reverse Proxy مع Authentication:
```nginx
server {
    listen 443 ssl;
    server_name ollama.yourserver.com;
    
    location / {
        auth_basic "Ollama Server";
        auth_basic_user_file /etc/nginx/.htpasswd;
        proxy_pass http://localhost:11434;
    }
}
```

---

## 📝 ملاحظات مهمة

1. **الشبكة:**
   - استخدم شبكة سريعة (1 Gbps+ موصى به)
   - لاتصال بطيء: استخدم نماذج أصغر

2. **الموارد:**
   - نموذج 70B يحتاج 64 GB RAM
   - نموذج 8B يحتاج 8 GB RAM
   - استخدم GPU للسرعة

3. **عدة مستخدمين:**
   - Ollama يدعم عدة طلبات في نفس الوقت
   - الأداء يعتمد على موارد الخادم

---

## ✅ الخلاصة

```
الكمبيوتر القوي:
1. شغّل Ollama مع OLLAMA_HOST=0.0.0.0:11434
2. افتح المنفذ 11434 في Firewall
3. سجّل النماذج القوية (llama3.1:70b, qwen2.5:72b)

الكمبيوتر العميل (Smart Mijharr):
1. أضف النموذج في صفحة النماذج
2. Base URL: http://[IP-الخادم]:11434
3. اختر النموذج كافتراضي
4. استمتع بالنماذج القوية!
```

**الآن يمكنك استخدام GPUs قوية على الخادم من أي جهاز!** 🚀

