import re

class DocumentaryScriptwriter:
    REQUIRED_BEATS=("hook","context","conflict","evidence","counterargument","resolution","payoff")

    @staticmethod
    def word_count(text):
        return len(re.findall(r"\b[\w’'-]+\b",text))

    def validate(self,text,minimum=1800,maximum=2200,source_ids=None):
        count=self.word_count(text)
        issues=[]
        if not minimum<=count<=maximum:
            issues.append(f"Narration word count {count} is outside {minimum}–{maximum}.")
        if not source_ids:
            issues.append("No source IDs supplied; factual claims need a source register.")
        for term in ("report","evidence","allegation"):
            if term not in text.lower():
                issues.append(f"Expected evidence-led concept missing: {term}")
        return {"word_count":count,"valid":not issues,"issues":issues}

    @staticmethod
    def assign_timecodes(scenes,wpm=145):
        cursor=0.0;rows=[]
        for scene in scenes:
            count=DocumentaryScriptwriter.word_count(scene["narration"])
            duration=count/float(wpm)*60
            rows.append({**scene,"start":cursor,"end":cursor+duration,"duration":duration,"words":count})
            cursor+=duration
        return rows
