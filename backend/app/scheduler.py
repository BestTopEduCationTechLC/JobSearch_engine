from apscheduler.schedulers.background import BackgroundScheduler


scheduler = BackgroundScheduler()


def start_scheduler() -> BackgroundScheduler:
    if not scheduler.running:
        scheduler.start()
    return scheduler
