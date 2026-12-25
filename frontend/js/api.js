/**
 * Storyverse REST API client (V0.2).
 */

async function request(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  let body = options.body;

  if (body && !(body instanceof FormData) && typeof body !== "string") {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(url, { ...options, headers, body });
  } catch {
    throw new Error(
      "Could not reach the local Storyverse server. Make sure it is running."
    );
  }

  if (response.status === 204) return null;

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    if (isJson && data) {
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail) && data.detail.length > 0) {
        message = data.detail.map((item) => item.msg || JSON.stringify(item)).join(" ");
      }
    } else if (typeof data === "string" && data.trim()) {
      message = data.trim();
    }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }
  return data;
}

function buildQuery(obj) {
  const params = new URLSearchParams();
  Object.entries(obj).forEach(([k, v]) => {
    if (v !== null && v !== undefined && String(v).trim() !== "" && v !== false) {
      params.set(k, String(v).trim());
    }
  });
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  // Dashboard
  getDashboard() {
    return request("/api/dashboard");
  },

  // Unified Search
  search({ q = "", universeId = "", seriesId = "", entityType = "", projectType = "", status = "", sort = "updated_desc", limit = 100 } = {}) {
    return request(
      `/api/search${buildQuery({
        q,
        universe_id: universeId,
        series_id: seriesId,
        entity_type: entityType,
        project_type: projectType,
        status,
        sort,
        limit,
      })}`
    );
  },

  // Universes
  listUniverses({ search = "", sort = "updated_desc", limit = null, offset = 0 } = {}) {
    return request(`/api/universes${buildQuery({ search, sort, limit, offset })}`);
  },
  getUniverse(id, { touch = false } = {}) {
    return request(`/api/universes/${id}${buildQuery({ touch })}`);
  },
  getUniverseTree(id) {
    return request(`/api/universes/${id}/tree`);
  },
  createUniverse(payload) {
    return request("/api/universes", { method: "POST", body: payload });
  },
  updateUniverse(id, payload) {
    return request(`/api/universes/${id}`, { method: "PATCH", body: payload });
  },
  uploadUniverseCover(id, file) {
    const fd = new FormData();
    fd.append("file", file);
    return request(`/api/universes/${id}/cover`, { method: "POST", body: fd });
  },
  removeUniverseCover(id) {
    return request(`/api/universes/${id}/cover`, { method: "DELETE" });
  },
  deleteUniverse(id, payload) {
    return request(`/api/universes/${id}`, { method: "DELETE", body: payload });
  },

  // Series
  listSeries({ universeId = null, status = "", search = "", sort = "order_asc", limit = null, offset = 0 } = {}) {
    return request(`/api/series${buildQuery({ universe_id: universeId, status, search, sort, limit, offset })}`);
  },
  getSeries(id, { touch = false } = {}) {
    return request(`/api/series/${id}${buildQuery({ touch })}`);
  },
  createSeries(payload) {
    return request("/api/series", { method: "POST", body: payload });
  },
  updateSeries(id, payload) {
    return request(`/api/series/${id}`, { method: "PATCH", body: payload });
  },
  uploadSeriesCover(id, file) {
    const fd = new FormData();
    fd.append("file", file);
    return request(`/api/series/${id}/cover`, { method: "POST", body: fd });
  },
  removeSeriesCover(id) {
    return request(`/api/series/${id}/cover`, { method: "DELETE" });
  },
  attachBookToSeries(seriesId, projectId, bookNumber = null) {
    return request(`/api/series/${seriesId}/books/attach`, {
      method: "POST",
      body: { project_id: projectId, book_number: bookNumber },
    });
  },
  reorderSeriesBooks(seriesId, projectIds) {
    return request(`/api/series/${seriesId}/books/reorder`, {
      method: "POST",
      body: { project_ids: projectIds },
    });
  },
  deleteSeries(id, payload) {
    return request(`/api/series/${id}`, { method: "DELETE", body: payload });
  },

  // Projects / Books
  listProjects({
    universeId = null,
    unassignedOnly = false,
    seriesId = null,
    standaloneOnly = false,
    projectType = "",
    status = "",
    search = "",
    sort = "updated_desc",
    limit = null,
    offset = 0,
  } = {}) {
    return request(
      `/api/projects${buildQuery({
        universe_id: unassignedOnly ? null : universeId,
        unassigned_only: unassignedOnly ? "true" : "",
        series_id: standaloneOnly ? null : seriesId,
        standalone_only: standaloneOnly ? "true" : "",
        project_type: projectType,
        status,
        search,
        sort,
        limit,
        offset,
      })}`
    );
  },
  getProject(id, { touch = false } = {}) {
    return request(`/api/projects/${id}${buildQuery({ touch })}`);
  },
  createProject(payload) {
    return request("/api/projects", { method: "POST", body: payload });
  },
  updateProject(id, payload) {
    return request(`/api/projects/${id}`, { method: "PATCH", body: payload });
  },
  uploadProjectCover(id, file) {
    const fd = new FormData();
    fd.append("file", file);
    return request(`/api/projects/${id}/cover`, { method: "POST", body: fd });
  },
  removeProjectCover(id) {
    return request(`/api/projects/${id}/cover`, { method: "DELETE" });
  },
  deleteProject(id) {
    return request(`/api/projects/${id}`, { method: "DELETE" });
  },

  // Parts
  listParts({ projectId = null, status = "", search = "", sort = "order_asc", limit = null, offset = 0 } = {}) {
    return request(`/api/parts${buildQuery({ project_id: projectId, status, search, sort, limit, offset })}`);
  },
  createPart(payload) {
    return request("/api/parts", { method: "POST", body: payload });
  },
  updatePart(id, payload) {
    return request(`/api/parts/${id}`, { method: "PATCH", body: payload });
  },
  reorderParts(projectId, partIds) {
    return request(`/api/projects/${projectId}/parts/reorder`, {
      method: "POST",
      body: { part_ids: partIds },
    });
  },
  deletePart(id) {
    return request(`/api/parts/${id}`, { method: "DELETE" });
  },

  // Settings & System
  getSettings() {
    return request("/api/settings");
  },
  updateSettings(payload) {
    return request("/api/settings", { method: "PATCH", body: payload });
  },
  listBackups() {
    return request("/api/backups");
  },
  createBackup(customDirectory = null) {
    return request("/api/backups", {
      method: "POST",
      body: { custom_directory: customDirectory || null },
    });
  },
  restoreBackup(filename, confirm = true) {
    return request("/api/backups/restore", {
      method: "POST",
      body: { filename, confirm },
    });
  },
  restoreUploadedBackup(file, confirm = true) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("confirm", confirm ? "true" : "false");
    return request("/api/backups/restore-upload", { method: "POST", body: fd });
  },
  importData(payload, duplicateStrategy = "skip", importTheme = false) {
    return request("/api/data/import", {
      method: "POST",
      body: {
        payload,
        duplicate_strategy: duplicateStrategy,
        import_theme: importTheme,
      },
    });
  },
  shutdownServer() {
    return request("/api/system/shutdown", { method: "POST" });
  },

  // Character Studio (V0.3)
  listCharacters({
    search = "",
    universeId = "",
    category = "",
    status = "",
    species = "",
    importance = "",
    seriesId = "",
    projectId = "",
    sort = "updated_desc",
    limit = 40,
    offset = 0,
  } = {}) {
    return request(
      `/api/characters${buildQuery({
        search,
        universe_id: universeId,
        category,
        status,
        species,
        importance,
        series_id: seriesId,
        project_id: projectId,
        sort,
        limit,
        offset,
      })}`
    );
  },
  getCharacter(id, { touch = false } = {}) {
    return request(`/api/characters/${id}${buildQuery({ touch })}`);
  },
  createCharacter(payload) {
    return request("/api/characters", { method: "POST", body: payload });
  },
  updateCharacter(id, payload) {
    return request(`/api/characters/${id}`, { method: "PATCH", body: payload });
  },
  deleteCharacter(id) {
    return request(`/api/characters/${id}`, { method: "DELETE" });
  },
  uploadCharacterImage(id, file) {
    const fd = new FormData();
    fd.append("file", file);
    return request(`/api/characters/${id}/image`, { method: "POST", body: fd });
  },
  removeCharacterImage(id) {
    return request(`/api/characters/${id}/image`, { method: "DELETE" });
  },
  saveCharacterSection(id, section, payload) {
    return request(`/api/characters/${id}/${section}`, { method: "PUT", body: payload });
  },
  addCharacterAlias(id, payload) {
    return request(`/api/characters/${id}/aliases`, { method: "POST", body: payload });
  },
  deleteCharacterAlias(id, aliasId) {
    return request(`/api/characters/${id}/aliases/${aliasId}`, { method: "DELETE" });
  },
  addCharacterAbility(id, payload) {
    return request(`/api/characters/${id}/abilities`, { method: "POST", body: payload });
  },
  updateCharacterAbility(id, abilityId, payload) {
    return request(`/api/characters/${id}/abilities/${abilityId}`, { method: "PATCH", body: payload });
  },
  deleteCharacterAbility(id, abilityId) {
    return request(`/api/characters/${id}/abilities/${abilityId}`, { method: "DELETE" });
  },
  addCharacterSkill(id, payload) {
    return request(`/api/characters/${id}/skills`, { method: "POST", body: payload });
  },
  deleteCharacterSkill(id, skillId) {
    return request(`/api/characters/${id}/skills/${skillId}`, { method: "DELETE" });
  },
  addDialogueSample(id, payload) {
    return request(`/api/characters/${id}/dialogue-samples`, { method: "POST", body: payload });
  },
  deleteDialogueSample(id, sampleId) {
    return request(`/api/characters/${id}/dialogue-samples/${sampleId}`, { method: "DELETE" });
  },
  addDevelopment(id, payload) {
    return request(`/api/characters/${id}/development`, { method: "POST", body: payload });
  },
  deleteDevelopment(id, devId) {
    return request(`/api/characters/${id}/development/${devId}`, { method: "DELETE" });
  },
  addCharacterAssociation(id, payload) {
    return request(`/api/characters/${id}/associations`, { method: "POST", body: payload });
  },
  deleteCharacterAssociation(id, assocId) {
    return request(`/api/characters/${id}/associations/${assocId}`, { method: "DELETE" });
  },

  // World Builder (V0.4)
  listLocationTypes() {
    return request("/api/location-types");
  },
  createLocationType(payload) {
    return request("/api/location-types", { method: "POST", body: payload });
  },
  listLocations({ universeId = "", parentLocationId = "", locationType = "", search = "", sort = "updated_desc", limit = 200, offset = 0 } = {}) {
    return request(`/api/locations${buildQuery({ universe_id: universeId, parent_location_id: parentLocationId, location_type: locationType, search, sort, limit, offset })}`);
  },
  getLocationsTree(universeId = "") {
    return request(`/api/locations/tree${buildQuery({ universe_id: universeId })}`);
  },
  getLocation(id, { touch = false } = {}) {
    return request(`/api/locations/${id}${buildQuery({ touch })}`);
  },
  createLocation(payload) {
    return request("/api/locations", { method: "POST", body: payload });
  },
  updateLocation(id, payload) {
    return request(`/api/locations/${id}`, { method: "PATCH", body: payload });
  },
  reorderLocations(locationIds) {
    return request("/api/locations/reorder", { method: "POST", body: { location_ids: locationIds } });
  },
  deleteLocation(id, payload) {
    return request(`/api/locations/${id}`, { method: "DELETE", body: payload });
  },
  uploadLocationCover(id, file) {
    const fd = new FormData();
    fd.append("file", file);
    return request(`/api/locations/${id}/cover`, { method: "POST", body: fd });
  },
  savePlanetDetails(id, payload) {
    return request(`/api/locations/${id}/planet-details`, { method: "PUT", body: payload });
  },
  uploadMapAsset(locationId, title, mapType, notes, file) {
    const fd = new FormData();
    fd.append("title", title);
    fd.append("map_type", mapType);
    fd.append("notes", notes);
    fd.append("file", file);
    return request(`/api/locations/${locationId}/maps`, { method: "POST", body: fd });
  },
  deleteMapAsset(mapId) {
    return request(`/api/maps/${mapId}`, { method: "DELETE" });
  },
  addMapMarker(mapId, payload) {
    return request(`/api/maps/${mapId}/markers`, { method: "POST", body: payload });
  },
  deleteMapMarker(markerId) {
    return request(`/api/map-markers/${markerId}`, { method: "DELETE" });
  },
  listCivilizations({ universeId = "", locationId = "", status = "", technologyLevel = "", search = "", sort = "updated_desc" } = {}) {
    return request(`/api/civilizations${buildQuery({ universe_id: universeId, location_id: locationId, status, technology_level: technologyLevel, search, sort })}`);
  },
  getCivilization(id) {
    return request(`/api/civilizations/${id}`);
  },
  createCivilization(payload) {
    return request("/api/civilizations", { method: "POST", body: payload });
  },
  updateCivilization(id, payload) {
    return request(`/api/civilizations/${id}`, { method: "PATCH", body: payload });
  },
  deleteCivilization(id) {
    return request(`/api/civilizations/${id}`, { method: "DELETE" });
  },
  listSpecies({ universeId = "", locationId = "", classification = "", status = "", search = "", sort = "updated_desc" } = {}) {
    return request(`/api/species${buildQuery({ universe_id: universeId, location_id: locationId, classification, status, search, sort })}`);
  },
  getSpecies(id) {
    return request(`/api/species/${id}`);
  },
  createSpecies(payload) {
    return request("/api/species", { method: "POST", body: payload });
  },
  updateSpecies(id, payload) {
    return request(`/api/species/${id}`, { method: "PATCH", body: payload });
  },
  deleteSpecies(id) {
    return request(`/api/species/${id}`, { method: "DELETE" });
  },
  linkLocationCiv(payload) {
    return request("/api/world-links/location-civilization", { method: "POST", body: payload });
  },
  unlinkLocationCiv(linkId) {
    return request(`/api/world-links/location-civilization/${linkId}`, { method: "DELETE" });
  },
  linkLocationSpecies(payload) {
    return request("/api/world-links/location-species", { method: "POST", body: payload });
  },
  unlinkLocationSpecies(linkId) {
    return request(`/api/world-links/location-species/${linkId}`, { method: "DELETE" });
  },
  linkCharacterLocation(payload) {
    return request("/api/world-links/character-location", { method: "POST", body: payload });
  },
  unlinkCharacterLocation(linkId) {
    return request(`/api/world-links/character-location/${linkId}`, { method: "DELETE" });
  },
  linkCharacterSpecies(payload) {
    return request("/api/world-links/character-species", { method: "POST", body: payload });
  },
  unlinkCharacterSpecies(linkId) {
    return request(`/api/world-links/character-species/${linkId}`, { method: "DELETE" });
  },
  linkCharacterCiv(payload) {
    return request("/api/world-links/character-civilization", { method: "POST", body: payload });
  },
  unlinkCharacterCiv(linkId) {
    return request(`/api/world-links/character-civilization/${linkId}`, { method: "DELETE" });
  },
  searchWorlds({ q = "", universeId = "", entityType = "" } = {}) {
    return request(`/api/world-search${buildQuery({ q, universe_id: universeId, entity_type: entityType })}`);
  },

  // Lore Database & Canon Management (V0.5)
  listLoreCategories() {
    return request("/api/lore-categories");
  },
  createLoreCategory(payload) {
    return request("/api/lore-categories", { method: "POST", body: payload });
  },
  listLore({ search = "", category = "", universeId = "", canonStatus = "", sort = "updated_desc", limit = 100, offset = 0 } = {}) {
    return request(`/api/lore${buildQuery({ search, category, universe_id: universeId, canon_status: canonStatus, sort, limit, offset })}`);
  },
  getLore(id) {
    return request(`/api/lore/${id}`);
  },
  createLore(payload) {
    return request("/api/lore", { method: "POST", body: payload });
  },
  updateLore(id, payload) {
    return request(`/api/lore/${id}`, { method: "PATCH", body: payload });
  },
  deleteLore(id) {
    return request(`/api/lore/${id}`, { method: "DELETE" });
  },
  listLoreVersions(id) {
    return request(`/api/lore/${id}/versions`);
  },
  restoreLoreVersion(id, versionId) {
    return request(`/api/lore/${id}/versions/${versionId}/restore`, { method: "POST" });
  },
  addLoreRelationship(id, payload) {
    return request(`/api/lore/${id}/relationships`, { method: "POST", body: payload });
  },
  deleteLoreRelationship(relId) {
    return request(`/api/lore-relationships/${relId}`, { method: "DELETE" });
  },
  addLoreReference(id, payload) {
    return request(`/api/lore/${id}/references`, { method: "POST", body: payload });
  },
  deleteLoreReference(refId) {
    return request(`/api/lore-references/${refId}`, { method: "DELETE" });
  },
  addLoreAssociation(id, payload) {
    return request(`/api/lore/${id}/associations`, { method: "POST", body: payload });
  },
  deleteLoreAssociation(assocId) {
    return request(`/api/lore-associations/${assocId}`, { method: "DELETE" });
  },
  addArtifactHistory(id, payload) {
    return request(`/api/lore/${id}/artifact-history`, { method: "POST", body: payload });
  },
  deleteArtifactHistory(eventId) {
    return request(`/api/artifact-history/${eventId}`, { method: "DELETE" });
  },

  // Relationships & Bloodlines (V0.6)
  getRelationshipMeta() {
    return request("/api/relationship-meta");
  },
  listRelationshipTypes() {
    return request("/api/relationship-types");
  },
  createRelationshipType(payload) {
    return request("/api/relationship-types", { method: "POST", body: payload });
  },
  searchRelationships({ q = "", universeId = "", status = "" } = {}) {
    return request(`/api/relationships/search${buildQuery({ q, universe_id: universeId, status })}`);
  },
  listRelationships({ search = "", universeId = "", characterId = "", category = "", relationshipType = "", status = "", sort = "updated_desc", limit = 120, offset = 0 } = {}) {
    return request(`/api/relationships${buildQuery({ search, universe_id: universeId, character_id: characterId, category, relationship_type: relationshipType, status, sort, limit, offset })}`);
  },
  getRelationship(id) {
    return request(`/api/relationships/${id}`);
  },
  createRelationship(payload) {
    return request("/api/relationships", { method: "POST", body: payload });
  },
  updateRelationship(id, payload) {
    return request(`/api/relationships/${id}`, { method: "PATCH", body: payload });
  },
  deleteRelationship(id) {
    return request(`/api/relationships/${id}`, { method: "DELETE" });
  },
  addRelationshipHistory(relId, payload) {
    return request(`/api/relationships/${relId}/history`, { method: "POST", body: payload });
  },
  deleteRelationshipHistory(historyId) {
    return request(`/api/relationship-history/${historyId}`, { method: "DELETE" });
  },
  getCharacterConnections(charId) {
    return request(`/api/characters/${charId}/connections`);
  },
  getFamilyTree(charId, maxGenerations = 3) {
    return request(`/api/characters/${charId}/family-tree${buildQuery({ max_generations: maxGenerations })}`);
  },
  upsertTraitExpression(charId, payload) {
    return request(`/api/characters/${charId}/trait-expressions`, { method: "POST", body: payload });
  },
  deleteTraitExpression(exprId) {
    return request(`/api/trait-expressions/${exprId}`, { method: "DELETE" });
  },
  listBloodlines({ search = "", universeId = "", status = "", sort = "updated_desc" } = {}) {
    return request(`/api/bloodlines${buildQuery({ search, universe_id: universeId, status, sort })}`);
  },
  getBloodline(id) {
    return request(`/api/bloodlines/${id}`);
  },
  getBloodlineLineage(id) {
    return request(`/api/bloodlines/${id}/lineage`);
  },
  createBloodline(payload) {
    return request("/api/bloodlines", { method: "POST", body: payload });
  },
  updateBloodline(id, payload) {
    return request(`/api/bloodlines/${id}`, { method: "PATCH", body: payload });
  },
  deleteBloodline(id) {
    return request(`/api/bloodlines/${id}`, { method: "DELETE" });
  },
  createBloodlineBranch(bloodlineId, payload) {
    return request(`/api/bloodlines/${bloodlineId}/branches`, { method: "POST", body: payload });
  },
  updateBloodlineBranch(branchId, payload) {
    return request(`/api/bloodline-branches/${branchId}`, { method: "PATCH", body: payload });
  },
  deleteBloodlineBranch(branchId) {
    return request(`/api/bloodline-branches/${branchId}`, { method: "DELETE" });
  },
  addBloodlineMember(bloodlineId, payload) {
    return request(`/api/bloodlines/${bloodlineId}/members`, { method: "POST", body: payload });
  },
  deleteBloodlineMember(membershipId) {
    return request(`/api/bloodline-members/${membershipId}`, { method: "DELETE" });
  },
  addBloodlineEvent(bloodlineId, payload) {
    return request(`/api/bloodlines/${bloodlineId}/events`, { method: "POST", body: payload });
  },
  deleteBloodlineEvent(eventId) {
    return request(`/api/bloodline-events/${eventId}`, { method: "DELETE" });
  },
  linkBloodlineTrait(bloodlineId, payload) {
    return request(`/api/bloodlines/${bloodlineId}/traits`, { method: "POST", body: payload });
  },
  unlinkBloodlineTrait(linkId) {
    return request(`/api/bloodline-traits/${linkId}`, { method: "DELETE" });
  },
  listInheritedTraits({ search = "", universeId = "", category = "" } = {}) {
    return request(`/api/inherited-traits${buildQuery({ search, universe_id: universeId, category })}`);
  },
  createInheritedTrait(payload) {
    return request("/api/inherited-traits", { method: "POST", body: payload });
  },
  updateInheritedTrait(id, payload) {
    return request(`/api/inherited-traits/${id}`, { method: "PATCH", body: payload });
  },
  deleteInheritedTrait(id) {
    return request(`/api/inherited-traits/${id}`, { method: "DELETE" });
  },

  // Timeline & Temporal Canon (V0.7)
  getTimelineMeta() {
    return request("/api/timeline-meta");
  },
  listTimeSystems(universeId = "") {
    return request(`/api/time-systems${buildQuery({ universe_id: universeId })}`);
  },
  createTimeSystem(payload) {
    return request("/api/time-systems", { method: "POST", body: payload });
  },
  updateTimeSystem(id, payload) {
    return request(`/api/time-systems/${id}`, { method: "PATCH", body: payload });
  },
  deleteTimeSystem(id) {
    return request(`/api/time-systems/${id}`, { method: "DELETE" });
  },
  addTimeUnit(tsId, payload) {
    return request(`/api/time-systems/${tsId}/units`, { method: "POST", body: payload });
  },
  deleteTimeUnit(unitId) {
    return request(`/api/time-units/${unitId}`, { method: "DELETE" });
  },
  listTimeConversions() {
    return request("/api/time-conversions");
  },
  createTimeConversion(payload) {
    return request("/api/time-conversions", { method: "POST", body: payload });
  },
  deleteTimeConversion(id) {
    return request(`/api/time-conversions/${id}`, { method: "DELETE" });
  },
  calculateTimeConversion(payload) {
    return request("/api/time-conversions/calculate", { method: "POST", body: payload });
  },
  listTimelines(universeId = "") {
    return request(`/api/timelines${buildQuery({ universe_id: universeId })}`);
  },
  createTimeline(payload) {
    return request("/api/timelines", { method: "POST", body: payload });
  },
  updateTimeline(id, payload) {
    return request(`/api/timelines/${id}`, { method: "PATCH", body: payload });
  },
  deleteTimeline(id) {
    return request(`/api/timelines/${id}`, { method: "DELETE" });
  },
  branchTimeline(tlId, payload) {
    return request(`/api/timelines/${tlId}/branch`, { method: "POST", body: payload });
  },
  compareTimelines(a, b) {
    return request(`/api/timelines/compare${buildQuery({ a, b })}`);
  },
  assignEventToTimeline(tlId, eventId, displayNote = "") {
    return request(`/api/timelines/${tlId}/events`, { method: "POST", body: { event_id: eventId, display_note: displayNote } });
  },
  removeEventFromTimeline(tlId, eventId) {
    return request(`/api/timelines/${tlId}/events/${eventId}`, { method: "DELETE" });
  },
  listEvents({ search = "", universeId = "", timelineId = "", characterId = "", locationId = "", category = "", canonStatus = "", precision = "", sort = "chrono_asc", limit = 60, offset = 0 } = {}) {
    return request(`/api/events${buildQuery({ search, universe_id: universeId, timeline_id: timelineId, character_id: characterId, location_id: locationId, category, canon_status: canonStatus, precision, sort, limit, offset })}`);
  },
  getEvent(id) {
    return request(`/api/events/${id}`);
  },
  createEvent(payload) {
    return request("/api/events", { method: "POST", body: payload });
  },
  updateEvent(id, payload) {
    return request(`/api/events/${id}`, { method: "PATCH", body: payload });
  },
  deleteEvent(id) {
    return request(`/api/events/${id}`, { method: "DELETE" });
  },
  addEventTimestamp(eventId, payload) {
    return request(`/api/events/${eventId}/timestamps`, { method: "POST", body: payload });
  },
  deleteEventTimestamp(tsId) {
    return request(`/api/event-timestamps/${tsId}`, { method: "DELETE" });
  },
  addEventParticipant(eventId, payload) {
    return request(`/api/events/${eventId}/participants`, { method: "POST", body: payload });
  },
  deleteEventParticipant(partId) {
    return request(`/api/event-participants/${partId}`, { method: "DELETE" });
  },
  addEventRelationship(payload) {
    return request("/api/event-relationships", { method: "POST", body: payload });
  },
  deleteEventRelationship(relId) {
    return request(`/api/event-relationships/${relId}`, { method: "DELETE" });
  },
  addChronologySource(eventId, payload) {
    return request(`/api/events/${eventId}/sources`, { method: "POST", body: payload });
  },
  deleteChronologySource(sourceId) {
    return request(`/api/chronology-sources/${sourceId}`, { method: "DELETE" });
  },
  getCharacterTimeline(charId) {
    return request(`/api/characters/${charId}/timeline`);
  },
  saveCharacterExperiencedTime(charId, payload) {
    return request(`/api/characters/${charId}/experienced-time`, { method: "PUT", body: payload });
  },
  listKnowledgeRecords({ characterId = "", eventId = "", search = "" } = {}) {
    return request(`/api/knowledge-records${buildQuery({ character_id: characterId, event_id: eventId, search })}`);
  },
  createKnowledgeRecord(payload) {
    return request("/api/knowledge-records", { method: "POST", body: payload });
  },
  deleteKnowledgeRecord(recId) {
    return request(`/api/knowledge-records/${recId}`, { method: "DELETE" });
  },
  listTemporalWarnings() {
    return request("/api/temporal-warnings");
  },

  // Stories & Chapters (V0.8)
  getStoryMeta() {
    return request("/api/story-meta");
  },
  getStructureLabels(projectId) {
    return request(`/api/projects/${projectId}/structure-labels`);
  },
  saveStructureLabels(projectId, payload) {
    return request(`/api/projects/${projectId}/structure-labels`, { method: "PUT", body: payload });
  },
  getStoryProgress({ projectId = "", seriesId = "" } = {}) {
    return request(`/api/story-progress${buildQuery({ project_id: projectId, series_id: seriesId })}`);
  },
  listTreatmentTemplates() {
    return request("/api/treatment-templates");
  },
  createTreatmentTemplate(payload) {
    return request("/api/treatment-templates", { method: "POST", body: payload });
  },
  deleteTreatmentTemplate(id) {
    return request(`/api/treatment-templates/${id}`, { method: "DELETE" });
  },
  listChapters({ projectId = "", partId = "", status = "", canonStatus = "", timelineId = "", search = "", sort = "number_asc", limit = 60, offset = 0 } = {}) {
    return request(`/api/chapters${buildQuery({ project_id: projectId, part_id: partId, status, canon_status: canonStatus, timeline_id: timelineId, search, sort, limit, offset })}`);
  },
  getChapter(id) {
    return request(`/api/chapters/${id}`);
  },
  createChapter(payload) {
    return request("/api/chapters", { method: "POST", body: payload });
  },
  updateChapter(id, payload) {
    return request(`/api/chapters/${id}`, { method: "PATCH", body: payload });
  },
  deleteChapter(id) {
    return request(`/api/chapters/${id}`, { method: "DELETE" });
  },
  reorderChapters(ids) {
    return request("/api/chapters/reorder", { method: "POST", body: { ids } });
  },
  importChapterText(payload) {
    return request("/api/chapters/import-text", { method: "POST", body: payload });
  },
  saveChapterContent(id, payload) {
    return request(`/api/chapters/${id}/content`, { method: "PUT", body: payload });
  },
  saveChapterTreatment(id, payload) {
    return request(`/api/chapters/${id}/treatment`, { method: "PUT", body: payload });
  },
  getChapterContinuity(id) {
    return request(`/api/chapters/${id}/continuity`);
  },
  createScene(chapterId, payload) {
    return request(`/api/chapters/${chapterId}/scenes`, { method: "POST", body: payload });
  },
  updateScene(sceneId, payload) {
    return request(`/api/scenes/${sceneId}`, { method: "PATCH", body: payload });
  },
  deleteScene(sceneId) {
    return request(`/api/scenes/${sceneId}`, { method: "DELETE" });
  },
  reorderScenes(ids) {
    return request("/api/scenes/reorder", { method: "POST", body: { ids } });
  },
  duplicateScene(sceneId) {
    return request(`/api/scenes/${sceneId}/duplicate`, { method: "POST" });
  },
  splitScene(sceneId, payload = {}) {
    return request(`/api/scenes/${sceneId}/split`, { method: "POST", body: payload });
  },
  combineScenes(sceneId, otherSceneId) {
    return request(`/api/scenes/${sceneId}/combine`, { method: "POST", body: { other_scene_id: otherSceneId } });
  },
  addSceneParticipant(sceneId, payload) {
    return request(`/api/scenes/${sceneId}/participants`, { method: "POST", body: payload });
  },
  deleteSceneParticipant(partId) {
    return request(`/api/scene-participants/${partId}`, { method: "DELETE" });
  },
  addStoryLink(payload) {
    return request("/api/story-links", { method: "POST", body: payload });
  },
  deleteStoryLink(linkId) {
    return request(`/api/story-links/${linkId}`, { method: "DELETE" });
  },
  listRevisions(scopeType, scopeId) {
    return request(`/api/revisions${buildQuery({ scope_type: scopeType, scope_id: scopeId })}`);
  },
  saveRevision(payload) {
    return request("/api/revisions", { method: "POST", body: payload });
  },
  compareRevisions(a, b) {
    return request(`/api/revisions/compare${buildQuery({ a, b })}`);
  },
  restoreRevision(revId) {
    return request(`/api/revisions/${revId}/restore`, { method: "POST" });
  },

  // Search & Continuity Engine (V0.9)
  globalSearch({ q = "", universeId = "", entityType = "", canonStatus = "", limit = 80 } = {}) {
    return request(`/api/global-search${buildQuery({ q, universe_id: universeId, entity_type: entityType, canon_status: canonStatus, limit })}`);
  },
  reindexGlobalSearch() {
    return request("/api/global-search/reindex", { method: "POST" });
  },
  getKnowledgeGraph({ focusType = "", focusId = "", maxNodes = 45 } = {}) {
    return request(`/api/knowledge-graph${buildQuery({ focus_type: focusType, focus_id: focusId, max_nodes: maxNodes })}`);
  },
  runContinuityScan(payload) {
    return request("/api/continuity/scan", { method: "POST", body: payload });
  },
  listContinuityRuns() {
    return request("/api/continuity/runs");
  },
  listContinuityIssues({ category = "", severity = "", status = "", search = "" } = {}) {
    return request(`/api/continuity/issues${buildQuery({ category, severity, status, search })}`);
  },
  updateContinuityIssue(id, payload) {
    return request(`/api/continuity/issues/${id}`, { method: "PATCH", body: payload });
  },
  getCharacterContinuityReport(charId) {
    return request(`/api/continuity/character-report/${charId}`);
  },
  getCanonAudit() {
    return request("/api/continuity/canon-audit");
  },
  getChangeImpact(entityType, entityId) {
    return request(`/api/continuity/impact${buildQuery({ entity_type: entityType, entity_id: entityId })}`);
  },
  getDuplicatesAndOrphans() {
    return request("/api/continuity/duplicates-orphans");
  },
  listPlotThreads({ status = "", category = "" } = {}) {
    return request(`/api/plot-threads${buildQuery({ status, category })}`);
  },
  createPlotThread(payload) {
    return request("/api/plot-threads", { method: "POST", body: payload });
  },
  updatePlotThread(id, payload) {
    return request(`/api/plot-threads/${id}`, { method: "PATCH", body: payload });
  },
  deletePlotThread(id) {
    return request(`/api/plot-threads/${id}`, { method: "DELETE" });
  },

  // Master AI Integration (V1.0)
  getAIMeta() {
    return request("/api/ai/meta");
  },
  getAIStatus() {
    return request("/api/ai/status");
  },
  saveAIConfig(payload) {
    return request("/api/ai/config", { method: "PUT", body: payload });
  },
  buildAIContextPackage(payload) {
    return request("/api/ai/context-package", { method: "POST", body: payload });
  },
  compileCharacterAIProfile(charId, behaviorMode = "Normal Dialogue", saveLabel = "") {
    return request(`/api/ai/characters/${charId}/profile${buildQuery({ behavior_mode: behaviorMode, save_label: saveLabel })}`);
  },
  getKnowledgeFirewall(charId) {
    return request(`/api/ai/characters/${charId}/knowledge-firewall`);
  },
  listSavedAIProfiles(charId) {
    return request(`/api/ai/characters/${charId}/saved-profiles`);
  },
  generateAIContent(payload) {
    return request("/api/ai/generate", { method: "POST", body: payload });
  },
  listAISessions() {
    return request("/api/ai/sessions");
  },
  createAISession(payload) {
    return request("/api/ai/sessions", { method: "POST", body: payload });
  },
  listAIMessages(sessionId) {
    return request(`/api/ai/sessions/${sessionId}/messages`);
  },
  deleteAISession(sessionId) {
    return request(`/api/ai/sessions/${sessionId}`, { method: "DELETE" });
  },
  listAIProposals(status = "") {
    return request(`/api/ai/proposals${buildQuery({ status })}`);
  },
  createAIProposal(payload) {
    return request("/api/ai/proposals", { method: "POST", body: payload });
  },
  decideAIProposal(id, decision, confirm, note = "") {
    return request(`/api/ai/proposals/${id}/decide`, { method: "POST", body: { decision, confirm, note } });
  },
};
