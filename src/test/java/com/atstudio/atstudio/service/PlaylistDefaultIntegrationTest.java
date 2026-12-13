package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.entity.Playlist;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.repository.PlaylistRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.image.CanonicalImageService;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import static org.assertj.core.api.Assertions.assertThat;

@DataJpaTest
@Import({JpaConfig.class, PlaylistService.class})
class PlaylistDefaultIntegrationTest {

    @Autowired PlaylistService service;
    @Autowired PlaylistRepository playlists;
    @Autowired UserRepository users;
    @MockitoBean StorageMutationCoordinator storage;
    @MockitoBean CanonicalImageService images;
    @MockitoBean PilotAccess pilot;

    @Test
    void onlyInactiveOrOtherOwnersPlaylistsStillAllowOneDefault() {
        User owner = user("owner");
        User other = user("other");
        Playlist inactive = playlists.save(Playlist.builder().user(owner).title("Archived").isActive(false).build());
        service.createDefaultPlaylist(other);

        service.createDefaultPlaylist(owner);
        service.createDefaultPlaylist(owner);

        assertThat(playlists.findAllByUserAndIsActiveTrueOrderByCreatedAtDesc(owner))
                .extracting(Playlist::getTitle).containsExactly("내 재생목록");
        assertThat(playlists.countByUserAndIsActiveTrue(other)).isOne();
        assertThat(playlists.findById(inactive.getId()).orElseThrow().isActive()).isFalse();
    }

    @ParameterizedTest
    @ValueSource(ints = {1, 3, 10})
    void resubscriptionPreservesRenamedAndFullLibraries(int activeCount) {
        User owner = user("returning");
        service.createDefaultPlaylist(owner);
        Playlist first = playlists.findAllByUserAndIsActiveTrueOrderByCreatedAtDesc(owner).get(0);
        first.update("Renamed", null, null);
        for (int i = 1; i < activeCount; i++) {
            playlists.save(Playlist.builder().user(owner).title("Mix " + i).build());
        }
        var before = playlists.findAllByUserAndIsActiveTrueOrderByCreatedAtDesc(owner);

        service.createDefaultPlaylist(owner);

        assertThat(playlists.findAllByUserAndIsActiveTrueOrderByCreatedAtDesc(owner))
                .containsExactlyInAnyOrderElementsOf(before);
        assertThat(first.getTitle()).isEqualTo("Renamed");
    }

    private User user(String name) {
        return users.save(User.builder().nickname(name).email(name + "@example.invalid").build());
    }
}
