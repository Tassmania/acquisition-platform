"""Acquisition platform operator package."""

from acquisition.campaign import Campaign, CampaignLoadError, load_campaign

__all__ = ["Campaign", "CampaignLoadError", "load_campaign"]

