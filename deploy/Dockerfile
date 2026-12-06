FROM nginx:1.27-alpine

RUN rm /etc/nginx/conf.d/default.conf
COPY deploy/nginx-app.conf /etc/nginx/conf.d/app.conf
COPY --chown=nginx:nginx . /usr/share/nginx/html/
# ลบไฟล์ที่ไม่ควรอยู่ใน web root
RUN rm -rf /usr/share/nginx/html/deploy \
           /usr/share/nginx/html/appscript-project \
           /usr/share/nginx/html/firebase.json \
           /usr/share/nginx/html/firestore.rules \
           /usr/share/nginx/html/storage.rules \
           /usr/share/nginx/html/CLAUDE.md \
           /usr/share/nginx/html/SETUP_GUIDE.md \
           /usr/share/nginx/html/.wrangler \
           /usr/share/nginx/html/.firebase

EXPOSE 80
