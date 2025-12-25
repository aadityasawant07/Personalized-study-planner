from datetime import timedelta, date
import math

def calculate_urgency(subject, current_date):
    """
    Calculate urgency based on exam date and difficulty.
    Formula: (Difficulty * Weight) + (1 / DaysUntilExam * Weight)
    """
    urgency = subject.difficulty * 0.5  # Base urgency from difficulty
    
    if subject.exam_date:
        days_until = (subject.exam_date - current_date).days
        if days_until <= 0:
            return 1000 # Critical!
        urgency += (10 / days_until) * 20 # Exam proximity acts as a multiplier
    
    return urgency

def generate_schedule(subjects, start_date, days_to_plan=30, daily_minutes=240, progress_map=None):
    """
    Generates a list of Tasks based on subjects and constraints.
    Returns a list of task data (dicts) to be added to DB.
    """
    if progress_map is None: progress_map = {}
    
    schedule = []
    current_date = start_date
    
    # Track remaining hours needed per subject (Total - Completed)
    remaining_minutes = {}
    for s in subjects:
        needed = (s.total_hours_needed * 60) - progress_map.get(s.id, 0)
        remaining_minutes[s.id] = max(0, needed) # Don't study if already done
    
    for day in range(days_to_plan):
        day_date = current_date + timedelta(days=day)
        minutes_available = daily_minutes
        
        # Filter subjects that still need study
        active_subjects = [s for s in subjects if remaining_minutes[s.id] > 0]
        
        if not active_subjects:
            break
            
        # Sort by urgency
        active_subjects.sort(key=lambda s: calculate_urgency(s, day_date), reverse=True)
        
        # Allocate time for today
        # Simple strategy: Divide available time among top 3 urgent subjects
        # or give 1 hour chunks to top N subjects
        
        slots = min(len(active_subjects), 3) # Max 3 different subjects per day
        if slots == 0: continue

        slot_duration = minutes_available // slots
        
        for i in range(slots):
            subject = active_subjects[i]
            # Verify we don't over-study
            needed = remaining_minutes[subject.id]
            actual_duration = min(slot_duration, needed)
            
            if actual_duration < 15: # Ignore tiny chunks
                continue
                
            task = {
                'subject_id': subject.id,
                'scheduled_date': day_date,
                'duration_minutes': int(actual_duration),
                'title': f"Study {subject.name}"
            }
            schedule.append(task)
            
            remaining_minutes[subject.id] -= actual_duration
            
    return schedule
