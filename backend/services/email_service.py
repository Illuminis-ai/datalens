"""
AWS SES email utility for sending analysis completion notifications.
"""

import os
import logging

logger = logging.getLogger(__name__)

SENDER = "support@illuminis.ai"


def send_analysis_complete_email(to_email: str, project_name: str, project_id: str):
    """Send an analysis-complete notification email via AWS SES."""
    from utils import get_boto3_session

    base_url = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173")
    project_url = f"{base_url}/?project={project_id}"

    subject = "Data Integrity Analysis Job Complete"

    body_html = (
        f"<p>The analysis for <strong>{project_name}</strong> is complete.</p>"
        f'<p>Please access the results by clicking <a href="{project_url}">here</a>.</p>'
    )
    body_text = (
        f"The analysis for {project_name} is complete. "
        f"Please access the results at: {project_url}"
    )

    try:
        session = get_boto3_session()
        ses = session.client("ses")
        ses.send_email(
            Source=SENDER,
            Destination={"ToAddresses": [to_email]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {
                    "Text": {"Data": body_text, "Charset": "UTF-8"},
                    "Html": {"Data": body_html, "Charset": "UTF-8"},
                },
            },
        )
        logger.info("Sent analysis-complete email to %s for project %s", to_email, project_id)
    except Exception as e:
        # Email failure should never block analysis results
        logger.error("Failed to send email to %s: %s", to_email, str(e))
