package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.playlist.*;
import com.atstudio.atstudio.entity.Playlist;
import com.atstudio.atstudio.entity.PlaylistTrack;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.key.PlaylistTrackId;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.image.CanonicalImageService;
import com.atstudio.atstudio.service.storage.StorageDomain;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import com.atstudio.atstudio.service.storage.StorageRoot;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
public class PlaylistService {

    private final PlaylistRepository playlistRepository;
    private final PlaylistTrackRepository playlistTrackRepository;
    private final UserRepository userRepository;
    private final TrackRepository trackRepository;
    private final UserSubscriptionRepository userSubscriptionRepository;
    private final StorageMutationCoordinator storageMutationCoordinator;
    private final CanonicalImageService canonicalImageService;
    private final PilotAccess pilot;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private LicenseEvidence evidence;

    // ── 3.1 POST /api/playlists ──────────────────────────────────────────────

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public PlaylistResponse createPlaylist(PlaylistCreateRequest request,
                                           MultipartFile thumbnailFile,
                                           CustomUserDetails userDetails) {
        PilotAccess.Library library = writeLibrary(userDetails, true);
        User user = library.grant().getUser();
        rejectPilotThumbnail(library, thumbnailFile);
        int maxPlaylists = library.maxPlaylists();
        if (playlistRepository.countByUserAndIsActiveTrue(user) >= maxPlaylists) {
            throw new BusinessException(BUSINESS_ERROR.PLAYLIST_LIMIT_EXCEEDED);
        }

        String thumbnailUrl = (thumbnailFile != null && !thumbnailFile.isEmpty())
                ? storageMutationCoordinator.store(
                        StorageDomain.PLAYLIST,
                        StorageRoot.PUBLIC,
                        canonicalImageService.canonicalizeThumbnail(thumbnailFile),
                        "playlists/thumbnails")
                : null;

        Playlist playlist = Playlist.builder()
                .title(request.getTitle())
                .description(request.getDescription())
                .thumbnail(thumbnailUrl)
                .user(user)
                .build();

        playlist = playlistRepository.save(playlist);
        return PlaylistResponse.from(playlist, 0, playlist.getThumbnail());
    }

    public int pilotCapacity(CustomUserDetails userDetails) {
        return pilot.playlistCapacity(userDetails.getId());
    }

    // ── 3.2 GET /api/playlists ───────────────────────────────────────────────

    public List<PlaylistListItemResponse> getMyPlaylists(CustomUserDetails userDetails) {
        PilotAccess.Library library = readLibrary(userDetails);
        User user = library.grant().getUser();

        List<Playlist> playlists = playlistRepository
                .findAllByUserAndIsActiveTrueOrderByCreatedAtDesc(user);

        List<Long> playlistIds = playlists.stream().map(Playlist::getId).toList();

        Map<Long, Long> countMap = countsFor(playlistIds, library);

        return playlists.stream()
                .map(p -> PlaylistListItemResponse.from(p, countMap.getOrDefault(p.getId(), 0L).intValue(),
                        visibleThumbnail(p, library)))
                .toList();
    }

    // ── 3.3 GET /api/playlists/{id} ──────────────────────────────────────────

    public PlaylistDetailResponse getPlaylistDetail(Long playlistId,
                                                     CustomUserDetails userDetails) {
        PilotAccess.Library library = readLibrary(userDetails);
        Playlist playlist = getOwnedPlaylist(playlistId, userDetails.getId());

        List<PlaylistTrackItemResponse> tracks = new ArrayList<>();
        for (PlaylistTrack item : playlistTrackRepository.findAllPlayableByPlaylistIdOrderByTrackOrderAsc(playlistId)) {
            if (library.includes(item.getId().getTrackId())) {
                int order = library.publishedIds().isPresent() ? tracks.size() : item.getTrackOrder();
                tracks.add(PlaylistTrackItemResponse.from(item, order));
            }
        }

        return PlaylistDetailResponse.from(playlist, tracks, visibleThumbnail(playlist, library));
    }

    // ── 3.4 POST /api/playlists/{id}/tracks ──────────────────────────────────

    @Transactional
    public void addTrack(Long playlistId,
                         PlaylistAddTrackRequest request,
                         CustomUserDetails userDetails) {
        PilotAccess.Library library = writeLibrary(userDetails, false);
        Playlist playlist = getOwnedPlaylistForUpdate(playlistId, userDetails.getId());
        requireSelected(library, request.trackId());

        Track track = trackRepository.findById(request.trackId())
                .filter(Track::isActive)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.TRACK_NOT_FOUND));

        PlaylistTrackId id = new PlaylistTrackId(playlistId, request.trackId());
        if (playlistTrackRepository.existsById(id)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_DUPLICATE);
        }

        int nextOrder = (int) playlistTrackRepository.countByIdPlaylistId(playlistId);

        PlaylistTrack playlistTrack = PlaylistTrack.builder()
                .id(id)
                .playlist(playlist)
                .track(track)
                .trackOrder(nextOrder)
                .build();

        playlistTrackRepository.save(playlistTrack);
    }

    // ── 3.4b POST /api/playlists/{id}/tracks/batch ─────────────────────────

    @Transactional
    public int addTracksBatch(Long playlistId,
                              PlaylistBatchAddTrackRequest request,
                              CustomUserDetails userDetails) {
        PilotAccess.Library library = writeLibrary(userDetails, false);
        Playlist playlist = getOwnedPlaylistForUpdate(playlistId, userDetails.getId());

        int currentOrder = (int) playlistTrackRepository.countByIdPlaylistId(playlistId);
        int added = 0;
        Set<Long> requestedTrackIds = new HashSet<>();

        for (Long trackId : request.trackIds()) {
            if (trackId == null || !library.includes(trackId) || !requestedTrackIds.add(trackId)) {
                continue;
            }
            PlaylistTrackId id = new PlaylistTrackId(playlistId, trackId);
            if (playlistTrackRepository.existsById(id)) {
                continue; // skip duplicates silently
            }

            Track track = trackRepository.findById(trackId)
                    .filter(Track::isActive)
                    .orElse(null);
            if (track == null) {
                continue; // skip invalid tracks
            }

            PlaylistTrack playlistTrack = PlaylistTrack.builder()
                    .id(id)
                    .playlist(playlist)
                    .track(track)
                    .trackOrder(currentOrder + added)
                    .build();

            playlistTrackRepository.save(playlistTrack);
            added++;
        }

        return added;
    }

    // ── 3.5 PUT /api/playlists/{id} ──────────────────────────────────────────

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public PlaylistResponse updatePlaylist(Long playlistId,
                                           PlaylistUpdateRequest request,
                                           MultipartFile thumbnailFile,
                                           CustomUserDetails userDetails) {
        PilotAccess.Library library = writeLibrary(userDetails, false);
        Playlist playlist = getOwnedPlaylistForUpdate(playlistId, userDetails.getId());
        rejectPilotThumbnail(library, thumbnailFile);

        String thumbnailUrl = playlist.getThumbnail();
        if (thumbnailFile != null && !thumbnailFile.isEmpty()) {
            thumbnailUrl = storageMutationCoordinator.replace(
                    StorageDomain.PLAYLIST,
                    StorageRoot.PUBLIC,
                    canonicalImageService.canonicalizeThumbnail(thumbnailFile),
                    "playlists/thumbnails",
                    playlist.getThumbnail());
        }

        playlist.update(request.getTitle(), request.getDescription(), thumbnailUrl);

        int trackCount = library.publishedIds().isPresent()
                ? countsFor(List.of(playlistId), library).getOrDefault(playlistId, 0L).intValue()
                : (int) playlistTrackRepository.countActiveByPlaylistId(playlistId);
        return PlaylistResponse.from(playlist, trackCount, visibleThumbnail(playlist, library));
    }

    // ── 3.6 PUT /api/playlists/{id}/tracks ───────────────────────────────────

    @Transactional
    public void reorderTracks(Long playlistId,
                              PlaylistReorderRequest request,
                              CustomUserDetails userDetails) {
        PilotAccess.Library library = writeLibrary(userDetails, false);
        getOwnedPlaylistForUpdate(playlistId, userDetails.getId());
        List<PlaylistTrack> playlistTracks = playlistTrackRepository
                .findAllByIdPlaylistIdOrderByTrackOrderAsc(playlistId);
        List<PlaylistTrack> activePlaylistTracks = playlistTracks.stream()
                .filter(item -> item.getTrack().isActive() && library.includes(item.getTrack().getId()))
                .toList();
        validatePlaylistReorderRequest(request, activePlaylistTracks);

        Map<Long, PlaylistTrack> tracksById = activePlaylistTracks.stream()
                .collect(Collectors.toMap(track -> track.getTrack().getId(), track -> track));
        for (PlaylistTrackOrderItem item : request.tracks()) {
            tracksById.get(item.trackId()).updateOrder(item.trackOrder());
        }

        int nextInactiveOrder = activePlaylistTracks.size();
        for (PlaylistTrack playlistTrack : playlistTracks) {
            if (!tracksById.containsKey(playlistTrack.getTrack().getId())) {
                playlistTrack.updateOrder(nextInactiveOrder++);
            }
        }
    }

    // ── 3.7 DELETE /api/playlists/{id}/tracks/{trackId} ──────────────────────

    @Transactional
    public void removeTrack(Long playlistId, Long trackId,
                            CustomUserDetails userDetails) {
        PilotAccess.Library library = writeLibrary(userDetails, false);
        getOwnedPlaylistForUpdate(playlistId, userDetails.getId());
        requireSelected(library, trackId);

        PlaylistTrackId id = new PlaylistTrackId(playlistId, trackId);
        PlaylistTrack playlistTrack = playlistTrackRepository.findById(id)
                .filter(item -> library.publishedIds().isEmpty() || item.getTrack().isActive())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        playlistTrackRepository.delete(playlistTrack);
        compactTrackOrders(playlistTrackRepository.findAllByIdPlaylistIdOrderByTrackOrderAsc(playlistId), trackId);
    }

    // ── 3.8 DELETE /api/playlists/{id} ───────────────────────────────────────

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public void deletePlaylist(Long playlistId, CustomUserDetails userDetails) {
        writeLibrary(userDetails, false);
        Playlist playlist = getOwnedPlaylistForUpdate(playlistId, userDetails.getId());
        playlistTrackRepository.deleteAllByIdPlaylistId(playlistId);
        String oldThumbnail = playlist.getThumbnail();
        playlist.deactivate();
        storageMutationCoordinator.deleteAfterCommit(
                StorageDomain.PLAYLIST,
                StorageRoot.PUBLIC,
                oldThumbnail);
    }

    /** Seed an empty library on subscription while preserving active playlists on resubscription. */
    @Transactional
    public void createDefaultPlaylist(User user) {
        if (playlistRepository.countByUserAndIsActiveTrue(user) > 0) {
            return;
        }

        Playlist playlist = Playlist.builder()
                .title("내 재생목록")
                .user(user)
                .build();
        playlistRepository.save(playlist);
    }

    // ── helpers ──────────────────────────────────────────────────────────────

    private PilotAccess.Library readLibrary(CustomUserDetails userDetails) {
        if (pilot.enabled()) return pilot.libraryForRead(userDetails.getId());
        return ordinaryLibrary(getUser(userDetails, false), false);
    }

    private PilotAccess.Library writeLibrary(CustomUserDetails userDetails, boolean creating) {
        User user = getUser(userDetails, creating || pilot.enabled() || evidence != null);
        return pilot.enabled() ? pilot.libraryForWrite(user) : ordinaryLibrary(user, true);
    }

    private User getUser(CustomUserDetails userDetails, boolean lock) {
        return (lock ? userRepository.findByIdForUpdate(userDetails.getId()) : userRepository.findById(userDetails.getId()))
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
    }

    private PilotAccess.Library ordinaryLibrary(User user, boolean write) {
        LocalDate today = evidence == null ? LocalDate.now() : LocalDate.now(PilotAccess.SEOUL);
        var subscription = (evidence != null && write
                ? userSubscriptionRepository.findActiveByUserForUpdate(user, today)
                : userSubscriptionRepository.findActiveByUser(user, today))
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
        if (evidence == null) return PilotAccess.Library.ordinary(subscription);
        var paid = write ? evidence.grant(user, subscription, today)
                : evidence.inspect(user, subscription, today)
                        .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
        return new PilotAccess.Library(subscription, java.util.Optional.empty(), paid.maxPlaylists());
    }

    private Map<Long, Long> countsFor(List<Long> playlistIds, PilotAccess.Library library) {
        if (playlistIds.isEmpty()) return Collections.emptyMap();
        List<Object[]> counts;
        if (library.publishedIds().isPresent()) {
            Set<Long> published = library.publishedIds().get();
            if (published.isEmpty()) return Collections.emptyMap();
            counts = playlistTrackRepository.countSelectedByPlaylists(playlistIds, published);
        } else {
            counts = playlistTrackRepository.countActiveByPlaylistIdIn(playlistIds);
        }
        return counts.stream().collect(Collectors.toMap(row -> (Long) row[0], row -> (Long) row[1]));
    }

    private static void requireSelected(PilotAccess.Library library, Long trackId) {
        if (!library.includes(trackId)) throw new BusinessException(BUSINESS_ERROR.TRACK_NOT_FOUND);
    }

    private static String visibleThumbnail(Playlist playlist, PilotAccess.Library library) {
        return library.publishedIds().isPresent() ? null : playlist.getThumbnail();
    }

    private static void rejectPilotThumbnail(PilotAccess.Library library, MultipartFile file) {
        if (library.publishedIds().isPresent() && file != null && !file.isEmpty())
            throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
    }

    private Playlist getOwnedPlaylist(Long playlistId, Long userId) {
        if (pilot.enabled()) {
            return playlistRepository.findByIdAndUser_IdAndIsActiveTrue(playlistId, userId)
                    .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        }
        Playlist playlist = playlistRepository.findById(playlistId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        if (!playlist.getUser().getId().equals(userId)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
        if (!playlist.isActive()) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND);
        }
        return playlist;
    }

    private Playlist getOwnedPlaylistForUpdate(Long playlistId, Long userId) {
        if (pilot.enabled()) {
            return playlistRepository.findOwnedForUpdate(playlistId, userId)
                    .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        }
        Playlist playlist = playlistRepository.findByIdForUpdate(playlistId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        if (!playlist.getUser().getId().equals(userId)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
        if (!playlist.isActive()) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND);
        }
        return playlist;
    }

    private void validatePlaylistReorderRequest(
            PlaylistReorderRequest request,
            List<PlaylistTrack> activePlaylistTracks) {
        if (request == null
                || request.tracks() == null
                || request.tracks().size() != activePlaylistTracks.size()) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
        }

        Set<Long> requestedTrackIds = new HashSet<>();
        Set<Integer> requestedOrders = new HashSet<>();
        for (PlaylistTrackOrderItem item : request.tracks()) {
            if (item == null || item.trackId() == null || item.trackOrder() == null
                    || item.trackOrder() < 0 || !requestedTrackIds.add(item.trackId())
                    || !requestedOrders.add(item.trackOrder())) {
                throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
            }
        }

        Set<Long> existingTrackIds = activePlaylistTracks.stream()
                .map(track -> track.getTrack().getId())
                .collect(Collectors.toSet());
        if (!requestedTrackIds.equals(existingTrackIds)) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
        }
        for (int order = 0; order < activePlaylistTracks.size(); order++) {
            if (!requestedOrders.contains(order)) {
                throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
            }
        }
    }

    private void compactTrackOrders(List<PlaylistTrack> playlistTracks, Long removedTrackId) {
        int order = 0;
        for (PlaylistTrack playlistTrack : playlistTracks) {
            if (!playlistTrack.getTrack().getId().equals(removedTrackId)) {
                playlistTrack.updateOrder(order++);
            }
        }
    }
}
