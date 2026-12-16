self.addEventListener('notificationclick',event=>{
 event.notification.close()
 event.waitUntil(clients.openWindow('/v2/#home'))
})
